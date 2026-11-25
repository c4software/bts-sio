---
description: "Le développement agentique, TP bonus : les briques d'un llm-proxy (authentification, surface, routage, partage équitable, relais, statistiques), le monter avec Docker Compose, y brancher les accès gratuits de NVIDIA et d'AMD (Token Lab), puis d'autres fournisseurs (OpenRouter, Groq, Mistral, OpenCode Go), protéger le proxy par une clé, garder les clés des fournisseurs dans un .env, puis y relier OpenCode et suivre sa consommation dans le tableau de bord."
---

# Le développement agentique : monter son propre proxy

::: details Sommaire
[[toc]]
:::

::: tip TP bonus
Ce TP est pour les étudiants en avance. Il n'est pas nécessaire pour la suite, mais il vous fait passer de l'autre côté : jusqu'ici vous utilisiez le proxy de la classe, cette fois c'est vous qui le faites tourner.
:::

Dans [le TP sur l'utilisation](./utilisation.md#brancher-un-modele), vous avez branché OpenCode sur plusieurs fournisseurs : NVIDIA, AMD, le proxy de la classe. Et dans [le TP sur les limites](./limites.md#cout-et-quotas), vous avez vu que les offres gratuites ont toutes leurs règles : 40 requêtes par minute ici, 20 là, un accès qui s'arrête au bout de 30 jours ailleurs.

Résultat : autant d'adresses que de fournisseurs, chacune avec sa clé et ses noms de modèles, et chaque agent (OpenCode, pi, Claude Code) doit les connaître tous. Le jour où l'accès AMD expire, il faut tout reconfigurer.

[llm-proxy](https://github.com/c4software/llm-proxy), le proxy que votre enseignant fait tourner pour la classe, règle ce problème. Vous montez le vôtre sur votre machine, en commençant par deux fournisseurs gratuits, NVIDIA et AMD, puis vous en ajoutez autant que vous voulez : OpenRouter, OpenCode Go, Groq, Mistral. Chacun ne coûte qu'une table de configuration et une variable.

## Prérequis

- Les TP [principe](./principe.md) et [utilisation](./utilisation.md) : la boucle d'un agent, OpenCode et son `opencode.json`.
- **Docker** et **Docker Compose** sur votre machine (`docker compose version`). Revoir [le cours Docker](/cours/docker.md) si besoin.
- Environ 2 Go d'espace disque libre : l'image du proxy (un peu plus de 700 Mo) et celle de SearXNG sont téléchargées au premier démarrage.
- `git`, `curl` et `jq`.
- Un compte **NVIDIA** et un compte **AMD AI Developer Program**, avec leurs clés (voir [le TP sur l'utilisation](./utilisation.md#brancher-un-modele)).
- Facultatif : un compte chez **OpenRouter**, **Groq** ou **Mistral**, ou un abonnement **OpenCode Go**, pour [ajouter d'autres fournisseurs](#ajouter-d-autres-fournisseurs).

## Objectifs

À la fin de ce TP vous saurez :

- expliquer à quoi sert un proxy devant des fournisseurs de modèles ;
- décrire les briques que traverse une requête, et retrouver celle qui a produit une erreur ;
- obtenir une clé d'API chez plusieurs fournisseurs (NVIDIA, AMD, OpenRouter, Groq, Mistral, OpenCode Go…), et comparer leurs limites ;
- déployer llm-proxy avec Docker Compose ;
- déclarer des fournisseurs compatibles OpenAI dans `data/config.toml`, sans jamais y écrire une clé ;
- protéger le proxy par une clé et vérifier qu'il refuse les autres ;
- y brancher OpenCode et suivre votre consommation dans le tableau de bord ;
- générer toute la configuration d'une nouvelle installation depuis le proxy lui-même.

## Le principe

Voici ce que vous allez construire :

![À gauche, vos agents (OpenCode avec son opencode.json, curl pour vérifier, le navigateur pour le tableau de bord /ui) envoient leurs requêtes avec la clé du proxy à llm-proxy, sur http://localhost:8000. Le proxy tourne sur votre machine avec Docker Compose ; il lit ses réglages dans data/config.toml (tables proxy, backends.nvidia et backends.amd) et ses secrets dans .env (PROXY_API_KEY, NVIDIA_API_KEY, AMD_API_KEY). Il vérifie la clé du proxy, lit le préfixe du modèle, remplace la clé par celle du fournisseur et envoie la requête à NVIDIA (integrate.api.nvidia.com, clé nvapi-, environ 40 requêtes par minute) pour les modèles nvidia/…, ou à AMD Token Lab (api.tokenlab.amd.com, clé tl-, 30 jours, 20 requêtes par minute) pour les modèles amd/…](./res/proxy_installation.svg)

Trois clés circulent dans ce schéma. La **clé du proxy** est la seule que vos agents connaissent ; les clés NVIDIA (`nvapi-…`) et AMD (`tl-…`) restent sur la machine du proxy dans un fichier `.env`.

Le fournisseur est choisi d'après le préfixe du nom de modèle : `amd/Gemma-4-31B-IT` part chez AMD, qui reçoit `Gemma-4-31B-IT`. Vous aviez vu ce mécanisme du côté client dans [le TP sur le principe](./principe.md#trois-api-pour-la-meme-chose). Cette fois vous écrivez la table de routage.

::: details Question : pourquoi ne pas simplement mettre la clé NVIDIA dans `opencode.json` ?
Pour un seul agent sur une seule machine, ça marcherait (avec `{env:NVIDIA_API_KEY}`, jamais la clé en clair). Mais :

- chaque agent (OpenCode, pi, Claude Code, Codex) doit connaître chaque fournisseur, avec sa propre syntaxe ;
- Claude Code parle l'API Anthropic et Codex l'API Responses : ils ne savent pas parler directement à NVIDIA ou à AMD, le proxy fait la traduction ;
- changer de fournisseur, c'est modifier tous les clients au lieu d'une ligne dans le proxy ;
- et si vous voulez partager l'accès (avec un binôme, avec une classe), donner sa clé NVIDIA revient à donner son compte. Avec le proxy, chacun a sa clé, que vous pouvez retirer sans toucher au reste.
:::

## Les briques du proxy

Avant de l'installer, regardons de quoi il est fait. llm-proxy est une pile Docker Compose dont le conteneur principal enchaîne plusieurs briques, toujours dans le même ordre pour chaque requête. Connaître cet ordre vous évite de chercher au hasard quand quelque chose ne marche pas.

### Autour du proxy : la pile

| Brique | Rôle | Dans ce TP |
|---|---|---|
| Le service `albert-proxy` | le proxy lui-même, une application Python (FastAPI) qui écoute sur le port 8000 | on le construit et on le démarre |
| Le service `searxng` | un moteur de recherche, utilisé seulement par l'outil `web_search` du proxy ; il n'a **pas de port** ouvert, seul le proxy peut le joindre | il tourne, on ne s'en sert pas |
| Le dossier `data/` | le **seul** dossier où le proxy écrit : sa configuration (`config.toml`), ses statistiques (`stats.db`), les conversations du chat ; il est sur votre disque, monté dans le conteneur | on y écrit `config.toml` |
| Le fichier `.env` | les **secrets** : la clé du proxy et celles des fournisseurs ; ignoré par Git | on le remplit |
| `docker-compose.override.yml` | **vos** ajouts au `docker-compose.yml` du projet, fusionnés par Docker Compose ; ignoré par Git | on y choisit l'image publiée et on y transmet les clés au conteneur |

### Dans le proxy : le trajet d'une requête

![Le trajet d'une requête dans le conteneur albert-proxy. À l'aller, cinq briques dans l'ordre : 1, l'authentification (la clé est-elle dans api_keys ? sinon 401) ; 2, la surface (OpenAI, Anthropic ou Responses, tout devient du chat) ; 3, le routage (amd/Gemma… va vers backends.amd, préfixe retiré) ; 4, la porte (si la part de tokens est dépassée, on attend son tour) ; 5, le relais (la clé du proxy est remplacée par celle du fournisseur). Au retour, le robinet compte les tokens dans stats.db et retraduit la réponse si besoin. À côté du trajet : le catalogue /v1/models, le tableau de bord /ui, les outils hébergés avec SearXNG, et le dossier data/. Autour du conteneur, .env et docker-compose.override.yml, lus par Docker Compose](./res/proxy_briques.svg)

Suivons la requête d'OpenCode pour `amd/Gemma-4-31B-IT`, brique par brique.

1. **L'authentification.** Le proxy lit d'abord l'en-tête `Authorization: Bearer …` et cherche la clé dans `[proxy].api_keys`. Absente ou fausse, il répond `401` (`invalid_api_key`) et s'arrête là. Le fournisseur n'est jamais prévenu.
2. **La surface.** Le proxy accepte les trois API vues dans [le TP sur le principe](./principe.md#trois-api-pour-la-meme-chose) : Chat Completions (OpenCode, curl), Messages d'Anthropic (Claude Code) et Responses (Codex). Nos fournisseurs ne parlent que Chat Completions, donc les deux autres sont traduites. Notre configuration minimale n'ouvre que la première, les autres répondent `404`.
3. **Le routage.** Le proxy lit le champ `model` et le préfixe `amd/` le dirige vers la table `[backends.amd]`, dont il retire le préfixe (AMD reçoit `Gemma-4-31B-IT`). Un préfixe inconnu donne `400` (`unknown_backend_prefix`). Un modèle que la table n'expose pas (nous verrons le réglage `models` avec [OpenRouter](#openrouter)) donne `404` (`model_not_found`).
4. **La porte.** Le partage équitable, que nous réglerons à la fin, accorde un quota de tokens par clé et par heure : une clé qui a déjà consommé sa part attend ici son tour, la requête est retardée mais jamais refusée. Les [quotas](#respecter-les-limites-des-fournisseurs) déclarés d'un fournisseur fonctionnent pareil, la requête attend qu'une place se libère dans sa minute. Sans réglage, la porte est grande ouverte.
5. **Le relais.** Le proxy remplace l'en-tête `Authorization` par la clé AMD (lue dans `.env` au démarrage) et envoie la requête à `https://api.tokenlab.amd.com/v1/chat/completions`. Si AMD refuse cette clé, l'erreur remontée est `upstream_auth_error` : le fournisseur a refusé, pas le proxy.

Au retour, la réponse traverse ce que le code du proxy appelle un « robinet ». Elle passe au fil de l'eau, y compris en flux mot par mot, mais le robinet lit au passage le nombre de tokens consommés et l'écrit dans `stats.db` avec la date, le modèle, la clé et la durée. Jamais le contenu. Pour un client Anthropic ou Responses, c'est aussi lui qui retraduit la réponse.

D'autres briques du proxy n'interviennent pas dans ce trajet :

- le catalogue (`/v1/models`) interroge chaque fournisseur, réunit les listes et ajoute les préfixes. C'est lui qui fait que `opencode models` voit `amd/…` et `nvidia/…` dans une seule liste ;
- le tableau de bord (`/ui`) lit `stats.db` pour les statistiques, propose un chat et affiche la configuration, sans jamais la modifier ;
- les outils hébergés (`web_search`, `ocr`…) sont exécutés par le proxy à la place du client quand un modèle les appelle ; `web_search` interroge SearXNG ;
- le dossier `data/` conserve tout ce qui doit survivre à un redémarrage.

Ce schéma sert pour tout le reste du TP : à chaque erreur, identifiez d'abord la brique qui a répondu. Entraînez-vous, retrouvez la brique d'origine de chacune de ces réponses et dites si la requête a atteint le fournisseur.

1. `invalid_api_key`
2. `unknown_backend_prefix`
3. `upstream_auth_error`
4. Une réponse correcte, mais qui arrive au bout de deux minutes, à la fin d'une longue session d'un agent.
5. `404` sur `/v1/messages`, en essayant Claude Code.
6. `model_not_found`, en demandant un modèle payant d'OpenRouter.

::: details Voir les réponses
1. L'authentification, brique 1 : la clé du proxy est absente ou fausse. Le fournisseur n'a rien reçu.
2. Le routage, brique 3 : aucune table `[backends.…]` ne porte ce préfixe. Le fournisseur n'a rien reçu.
3. Le relais, brique 5 : le proxy a bien envoyé la requête, mais le fournisseur a refusé sa clé (clé fausse, expirée, ou pas transmise au conteneur).
4. Probablement la porte, brique 4 : la clé a dépassé sa part de tokens de l'heure, et la requête a attendu son tour avant de partir. Le fournisseur l'a reçue, en retard. (Un fournisseur lent ou surchargé donne le même symptôme : le tableau de bord et le journal permettent de trancher.)
5. La surface, brique 2 : la surface Anthropic n'est pas activée (`[anthropic]` absente de `config.toml`). Le fournisseur n'a rien reçu.
6. Le routage, brique 3 : le préfixe `openrouter/` est connu, mais la table n'expose que certains modèles (réglage `models`). Le fournisseur n'a rien reçu.
:::

## Obtenir les clés des fournisseurs

### NVIDIA

Vous l'avez normalement déjà fait dans [le TP sur l'utilisation](./utilisation.md#nvidia) : un compte sur [build.nvidia.com](https://build.nvidia.com/), un numéro de téléphone vérifié, et une clé qui commence par `nvapi-`. Le point d'accès est `https://integrate.api.nvidia.com/v1`, compatible OpenAI.

### AMD (Token Lab)

Même chose : la création de la clé (`tl-…`) est décrite dans [le TP sur l'utilisation](./utilisation.md#amd), avec ses conditions. Le point d'accès est `https://api.tokenlab.amd.com/v1`, compatible OpenAI. L'accès s'arrête au bout de 30 jours, ce qui est une bonne raison de passer par un proxy : quand il expire, vous retirez une table de la configuration et vos agents voient simplement des modèles en moins.

Avant d'aller plus loin, vérifiez que chaque clé marche directement, sans proxy :

```bash
export NVIDIA_API_KEY="nvapi-…"
export AMD_API_KEY="tl-…"

curl -s -H "Authorization: Bearer $NVIDIA_API_KEY" https://integrate.api.nvidia.com/v1/models | jq -r '.data[].id' | head -5
curl -s -H "Authorization: Bearer $AMD_API_KEY" https://api.tokenlab.amd.com/v1/models | jq -r '.data[].id'
```

::: tip Point de contrôle
Les deux commandes affichent une liste de modèles. Si l'une d'elles répond par une erreur, inutile d'aller plus loin : le proxy ne fera pas mieux que la clé qu'on lui donne.
:::

## Installer llm-proxy

### Récupérer le projet

```bash
git clone https://github.com/c4software/llm-proxy.git
cd llm-proxy
```

Vous y retrouvez [la pile](#autour-du-proxy-la-pile) décrite plus haut. Le service du proxy s'appelle `albert-proxy`, du nom du premier fournisseur pour lequel il a été écrit (Albert, l'API de l'État).

### Les secrets : le fichier `.env`

Toutes les clés vont dans un fichier `.env`, à la racine du projet. Partez de l'exemple fourni :

```bash
cp .env.example .env
```

Puis générez une clé pour votre proxy (n'importe quelle chaîne longue et aléatoire fait l'affaire) et un secret pour SearXNG :

```bash
python3 -c "import uuid; print(uuid.uuid4())"
openssl rand -hex 32
```

Complétez `.env`, les autres lignes restent vides :

```ini
PROXY_API_KEY=la-cle-generee-par-python
NVIDIA_API_KEY=nvapi-…
AMD_API_KEY=tl-…
SEARXNG_SECRET=la-valeur-generee-par-openssl
```

::: danger Le .env ne quitte jamais votre machine
Vérifiez qu'il est bien ignoré par Git :

```bash
git check-ignore -v .env
```

La commande doit afficher la ligne du `.gitignore` qui l'ignore. Une clé NVIDIA ou AMD poussée sur GitLab, c'est votre compte utilisé par n'importe qui, et des robots parcourent les dépôts publics à la recherche de ce genre de clé en quelques minutes.
:::

### Les réglages : `data/config.toml`

Toute la configuration du proxy tient dans un seul fichier, `data/config.toml`. Au premier démarrage, s'il n'existe pas, le proxy le crée à partir d'un exemple très complet (`data/config.example.toml`, à lire pour votre culture). Nous allons plutôt écrire le nôtre, réduit à l'essentiel, avant le premier démarrage :

```toml
# data/config.toml

[proxy]
# Les clés acceptées par le proxy. Une liste vide = proxy ouvert à tous !
api_keys = ["${PROXY_API_KEY}"]

# Le nom de la table est le préfixe des modèles : nvidia/…
[backends.nvidia]
url = "https://integrate.api.nvidia.com"
api_key = "${NVIDIA_API_KEY}"

# … et amd/…
[backends.amd]
url = "https://api.tokenlab.amd.com"
api_key = "${AMD_API_KEY}"
```

`${NVIDIA_API_KEY}` est remplacé au démarrage par la variable d'environnement du même nom, le fichier ne contient donc aucun secret. L'`url` s'écrit sans `/v` parce que le proxy ajoute le chemin demandé par le client (`/v1/models`, `/v1/chat/completions`…). Tout le reste prend sa valeur par défaut, décrite dans [la documentation de la configuration](https://github.com/c4software/llm-proxy/blob/master/docs/configuration.md).

::: details Question : que se passerait-il avec `api_keys = []` ?
Le proxy serait ouvert. N'importe qui capable de joindre votre machine sur le port 8000, un camarade sur le même Wi-Fi par exemple, pourrait utiliser vos clés NVIDIA et AMD sans même les connaître. Le piège est classique : un proxy transforme une clé secrète en service accessible à tous. D'où la première ligne de notre configuration.
:::

### Transmettre les clés au conteneur

Dernier piège : le `.env` est lu par Docker Compose, mais une variable n'arrive dans le conteneur que si le service la demande dans sa section `environment:`. Le `docker-compose.yml` du projet transmet `PROXY_API_KEY` et ne connaît ni NVIDIA ni AMD.

Plutôt que de modifier le fichier du projet, qui serait écrasé à la prochaine mise à jour, ajoutez un `docker-compose.override.yml`. Docker Compose le fusionne automatiquement avec le premier, et le projet l'ignore déjà dans Git :

```yaml
# docker-compose.override.yml
services:
  albert-proxy:
    # L'image publiée par le projet, plutôt que la construire sur place.
    image: ghcr.io/c4software/llm-proxy:latest
    environment:
      NVIDIA_API_KEY: "${NVIDIA_API_KEY}"
      AMD_API_KEY: "${AMD_API_KEY}"
```

Avec la ligne `image:`, vous prenez l'image publique que le projet publie à chaque nouvelle version, au lieu de la construire sur place, ce qui prend plusieurs minutes. Sans elle, Docker Compose suit le `build:` du `docker-compose.yml`.

Vérifiez la fusion (attention, cette commande affiche les clés en clair, ne la faites pas en partageant votre écran) :

```bash
docker compose config | grep -A6 "environment:"
```

::: tip Trois fichiers à écrire
`.env`, `data/config.toml` et `docker-compose.override.yml` : écrivez-les à la main cette fois, pour savoir qui lit quoi. Pour les fois suivantes, [le proxy les génère](#generer-sa-configuration) à son premier démarrage.
:::

## Démarrer le proxy

```bash
docker compose pull         # télécharge les images (proxy et SearXNG)
docker compose up -d
```

La première fois, le téléchargement prend une minute ou deux selon la connexion. Les fois suivantes, le démarrage est immédiat.

Regardez ensuite le journal du proxy :

```bash
docker compose logs albert-proxy | grep -E "backend|auth"
```

```
INFO backend nvidia → https://integrate.api.nvidia.com | sans quota, contacté à la demande | clé : injectée
INFO backend nvidia : aucune injection de tool_choice
INFO backend amd → https://api.tokenlab.amd.com | sans quota, contacté à la demande | clé : injectée
INFO backend amd : aucune injection de tool_choice
INFO auth proxy ACTIVE : 1 clé(s) acceptée(s), /healthz exempté
```

Vérifiez que les deux backends sont là, chacun avec `clé : injectée`, et que l'authentification est active. Les lignes `tool_choice` concernent un réglage dont nos fournisseurs n'ont pas besoin.

::: details Le conteneur redémarre en boucle avec « unable to open database file » ?
Le proxy écrit dans le dossier `data/` de votre machine, sous l'identité `PUID:PGID` du `.env` (1000 par défaut, le premier utilisateur d'une machine Linux). Si ce n'est pas votre identifiant (`id -u`), corrigez `PUID` et `PGID`. Avec Docker rootless, votre utilisateur correspond à `root` dans le conteneur : mettez `PUID=0` et `PGID=0`.
:::

## Vérifier avec curl

Comme pour le proxy de la classe, l'adresse et la clé vont dans des variables d'environnement. Reprenez les mêmes noms que dans le TP précédent, votre `opencode.json` marchera sans changement.

```bash
export LLM_PROXY_URL="http://localhost:8000"
export LLM_PROXY_API_KEY="la-cle-du-proxy"   # la valeur de PROXY_API_KEY
```

Puis, dans l'ordre :

```bash
# 1. le catalogue, avec la clé
curl -s -H "Authorization: Bearer $LLM_PROXY_API_KEY" "$LLM_PROXY_URL/v1/models" | jq -r '.data[].id'

# 2. le même, sans la clé
curl -s "$LLM_PROXY_URL/v1/models" | jq -r .error.type

# 3. une vraie question, à un modèle AMD
curl -s "$LLM_PROXY_URL/v1/chat/completions" \
  -H "Authorization: Bearer $LLM_PROXY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "amd/Gemma-4-31B-IT", "messages": [{"role": "user", "content": "Réponds uniquement par le mot OK."}]}' \
  | jq -r '.choices[0].message.content'
```

![Dans un terminal, dans le dossier llm-proxy : docker compose ps montre albert-proxy et searxng en bonne santé ; curl sur /v1/models avec la clé liste les modèles de NVIDIA préfixés par nvidia/ (nemotron-3.5-lightning, qwen3.8-coder, deepseek-v4.1-flash…) puis ceux d'AMD préfixés par amd/ (Gemma-4-31B-IT, DeepSeek-V4.1-Flash, Qwen3.8-27B, MiniCPM5-2B) ; le même curl sans la clé renvoie invalid_api_key ; opencode run avec le modèle llmproxy/amd/Gemma-4-31B-IT répond OK](./res/proxy_terminal.png)

Le catalogue réunit les deux fournisseurs, chacun sous son préfixe. Remarquez `nvidia/nvidia/nemotron-…` : le premier `nvidia/` est le nom de votre table, le second fait partie du nom du modèle chez NVIDIA (qui sert aussi des modèles `qwen/…` ou `deepseek-ai/…`).

::: tip Point de contrôle
Vous obtenez la liste des modèles avec la clé, `invalid_api_key` sans, et `OK` à la troisième commande. Essayez aussi la troisième avec un modèle NVIDIA.
:::

::: details Question : que se passe-t-il si vous oubliez une variable dans `docker-compose.override.yml` ?
Faites l'essai : retirez la ligne `AMD_API_KEY`, puis `docker compose up -d`. Le service est recréé avec le nouvel environnement, et le journal comme le catalogue le font voir :

- au démarrage, le journal prévient : `variables d'environnement absentes ou vides […] : AMD_API_KEY (une clé dans .env doit AUSSI être transmise au conteneur […])` ;
- les modèles `amd/…` disparaissent de `/v1/models`, sans clé AMD refuse de donner son catalogue ;
- une question à `amd/Gemma-4-31B-IT` répond `upstream_auth_error` : AMD a refusé la clé du proxy, ce n'est pas le proxy qui a refusé la vôtre.

Avec un préfixe inconnu (`"model": "mistral/x"`), le proxy répond `unknown_backend_prefix` en rappelant les préfixes qu'il connaît. Remettez la ligne avant de continuer.
:::

## Brancher OpenCode

Rien à réécrire : l'`opencode.json` du [TP précédent](./utilisation.md#le-proxy-de-la-classe) lit déjà `LLM_PROXY_URL` et `LLM_PROXY_API_KEY`. Il suffit d'y déclarer les modèles de votre proxy, par exemple un modèle de chaque fournisseur :

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "llmproxy/amd/Gemma-4-31B-IT",
  "providers": {
    "llmproxy": {
      "name": "Mon llm-proxy",
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": {
        "baseURL": "{env:LLM_PROXY_URL}/v1",
        "apiKey": "{env:LLM_PROXY_API_KEY}"
      },
      "models": {
        "amd/Gemma-4-31B-IT": {
          "name": "Gemma 4 31B (AMD)",
          "capabilities": { "tools": true, "input": ["text"], "output": ["text"] },
          "limit": { "context": 131072, "output": 8192 }
        },
        "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b": {
          "name": "Nemotron 3.5 Lightning (NVIDIA)",
          "capabilities": { "tools": true, "input": ["text"], "output": ["text"] },
          "limit": { "context": 32768, "output": 4096 }
        }
      }
    }
  }
}
```

Puis, dans un dossier de travail :

```bash
opencode models | grep llmproxy
opencode run "Réponds uniquement par le mot OK."
opencode run --model llmproxy/nvidia/nvidia/nemotron-3.5-lightning-30b-a3b "Réponds uniquement par le mot OK."
```

```
> build · amd/Gemma-4-31B-IT
OK
> build · nvidia/nvidia/nemotron-3.5-lightning-30b-a3b
OK
```

Passer d'AMD à NVIDIA, c'est changer de modèle dans `/models`, sans toucher à aucune clé.

::: tip Sans écrire la liste des modèles
Un `opencode.json` écrit à la main ne connaît que les modèles qu'on y a déclarés. Le tableau de bord propose une autre façon : **Configuration → Clients → OpenCode** donne un plugin, `llm-proxy.ts`, à poser dans `~/.config/opencode/plugins/`. Il lit lui aussi `LLM_PROXY_URL` et `LLM_PROXY_API_KEY`, déclare le provider `llmproxy` d'après le catalogue du proxy (relu toutes les 5 minutes) et branche les outils du proxy. Un fournisseur ajouté au proxy apparaît alors dans OpenCode sans rien modifier.
:::

::: tip Que se passe-t-il derrière ?
Chaque requête d'OpenCode suit [le trajet décrit plus haut](#dans-le-proxy-le-trajet-d-une-requete) : votre clé de proxy ne part jamais chez AMD, et la clé AMD ne part jamais chez OpenCode.
:::

## Ajouter d'autres fournisseurs

NVIDIA et AMD ne sont qu'un début. Tout fournisseur compatible OpenAI se branche de la même façon : une table de plus dans `config.toml`, une variable de plus dans `.env` et dans l'override, et vos agents n'ont rien à changer.

::: warning Des offres qui changent tous les mois
Relevé le 15 novembre 2026. Les offres gratuites apparaissent, changent de limites et disparaissent : GitHub Models a fermé fin juillet 2026, Cerebras demande désormais une carte bancaire. Vérifiez toujours la page du fournisseur avant de vous inscrire.
:::

| Fournisseur | Prix | Limites | Point fort | Préfixe dans ce TP |
|---|---|---|---|---|
| NVIDIA | gratuit | environ 40 requêtes / min | les modèles Nemotron | `nvidia/` |
| AMD Token Lab | gratuit | 20 requêtes / min, 30 jours | sans carte bancaire | `amd/` |
| OpenRouter | modèles `:free` gratuits | 20 requêtes / min, 50 par jour | des centaines de modèles, une seule clé | `openrouter/` |
| Groq | gratuit (plan Developer) | 30 requêtes / min, 1 000 par jour, selon le modèle | très rapide | `groq/` |
| Mistral | gratuit (plan Experiment) | affichées dans la console | un éditeur français, des modèles pour le code | `mistral/` |
| OpenCode Go | 10 $ par mois | un budget en dollars par modèle | une trentaine de modèles récents | `go/` |

Nous détaillons ci-dessous OpenRouter, Groq, Mistral et OpenCode Go. Choisissez-en un ou deux : inutile de tout ouvrir.

### OpenRouter

[OpenRouter](https://openrouter.ai/) est un proxy, comme celui que vous montez : une seule clé et une seule adresse pour des centaines de modèles venus de dizaines d'éditeurs. Beaucoup sont payants, une partie est gratuite et leur nom se termine par `:free`.

Pour la clé : créez un compte sur [openrouter.ai](https://openrouter.ai/), puis une clé dans **Keys** (elle commence par `sk-or-`). Le point d'accès est `https://openrouter.ai/api/v1`, compatible OpenAI :

```toml
[backends.openrouter]
url = "https://openrouter.ai/api"
api_key = "${OPENROUTER_API_KEY}"
```

Les modèles gratuits s'écrivent alors `openrouter/<éditeur>/<modèle>:free`, par exemple `openrouter/nvidia/nemotron-3.5-lightning:free` ou `openrouter/google/gemma-4-31b-it:free`.

Le catalogue d'OpenRouter compte des centaines de modèles, payants pour la plupart. Le réglage `models` ne garde que ceux qui correspondent à un motif (le nom sans le préfixe `openrouter/`, `*` pour « n'importe quoi ») :

```toml
[backends.openrouter]
url = "https://openrouter.ai/api"
api_key = "${OPENROUTER_API_KEY}"
models = ["*:free"]
```

Les autres disparaissent de `/v1/models`, et une requête qui les vise reçoit `404` (`model_not_found`) sans partir chez OpenRouter. Pour lister ceux qui restent :

```bash
curl -s -H "Authorization: Bearer $LLM_PROXY_API_KEY" "$LLM_PROXY_URL/v1/models" | jq -r '.data[].id' | grep '^openrouter/'
```

Le même réglage sert pour tout fournisseur dont on ne veut proposer qu'une partie du catalogue (`models = ["qwen3*", "gpt-oss-120b"]`).

::: warning Les limites des modèles gratuits
D'après [la documentation d'OpenRouter](https://openrouter.ai/docs/api/reference/limits) (relevée le 14 novembre 2026), les modèles `:free` sont limités à 20 requêtes par minute et 50 requêtes par jour ; la limite passe à 1 000 par jour une fois que vous avez acheté au moins 10 crédits (environ 10 $). Pour un agent, qui fait une requête par tour de boucle, 50 par jour c'est une petite tâche. Au-delà, OpenRouter répond `429`.

Deux précautions en plus :

- sans le réglage `models`, le catalogue du proxy liste aussi les modèles payants d'OpenRouter : sans crédits sur le compte, ils répondent par une erreur, mais vérifiez toujours le `:free` à la fin du nom ;
- certains modèles gratuits ne sont proposés que si vous acceptez, dans les réglages de confidentialité d'OpenRouter, que vos échanges puissent être conservés ou servir à l'entraînement. Relisez [ce qui part chez un tiers](./limites.md#vos-donnees-partent-chez-un-tiers) avant de cocher la case.
:::

### Groq

[Groq](https://groq.com/) fabrique ses propres puces d'inférence, et ses réponses arrivent très vite. Ça se sent avec un agent qui enchaîne les tours. Son plan gratuit (**Developer**) ne demande pas de carte bancaire. Les limites dépendent du modèle : pour `openai/gpt-oss-120b`, 30 requêtes par minute, 1 000 par jour et 200 000 tokens par jour (d'après [sa page des limites](https://console.groq.com/docs/rate-limits), relevée le 15 novembre 2026). Les limites exactes de votre compte sont dans la console.

Pour la clé : un compte sur [console.groq.com](https://console.groq.com/), puis **API Keys** (elle commence par `gsk_`). Le point d'accès compatible OpenAI est `https://api.groq.com/openai/v1` :

```toml
[backends.groq]
url = "https://api.groq.com/openai"
api_key = "${GROQ_API_KEY}"
```

Les modèles s'écrivent alors `groq/openai/gpt-oss-120b`, `groq/llama-3.3-70b-versatile`… Le catalogue de Groq change souvent : listez-le avec `/v1/models`, comme pour les autres.

### Mistral

[Mistral AI](https://mistral.ai/) est un éditeur français de modèles, dont certains sont faits pour le code (Codestral, Devstral). Sa plateforme d'API a un plan gratuit, **Experiment**, qui demande un numéro de téléphone vérifié mais pas de carte bancaire. Mistral ne publie plus de limites chiffrées pour ce plan : elles s'affichent dans la console, page **Limits**.

Pour la clé : un compte sur [console.mistral.ai](https://console.mistral.ai/), activez le plan Experiment, puis créez une clé dans **API Keys**. Le point d'accès est `https://api.mistral.ai/v1` :

```toml
[backends.mistral]
url = "https://api.mistral.ai"
api_key = "${MISTRAL_API_KEY}"
```

Les modèles s'écrivent `mistral/<modèle>`, par exemple `mistral/mistral-small-latest` ou `mistral/codestral-latest`.

::: warning Gratuit, mais pas sans contrepartie
Le plan Experiment est fait pour essayer : d'après les conditions relevées par plusieurs comparatifs, vos échanges peuvent servir à entraîner les modèles, sauf si vous le refusez dans les réglages. C'est le cas de beaucoup d'offres gratuites (Gemini, certains modèles `:free` d'OpenRouter…). Relisez [ce qui part chez un tiers](./limites.md#vos-donnees-partent-chez-un-tiers).
:::

### OpenCode Go

[OpenCode Go](https://opencode.ai/docs/go/) est l'abonnement d'OpenCode : 10 $ par mois pour une trentaine de modèles récents (GLM, Kimi, DeepSeek, Qwen, MiniMax…), choisis pour coder. Payant, donc, mais parmi ce qui existe pour utiliser de bons modèles avec un agent c'est l'un des moins chers, et la plupart ne gardent aucune donnée (0 jour de conservation, pas d'entraînement, d'après la page de l'offre relevée le 14 novembre 2026).

Les limites sont exprimées en dollars par modèle : chaque modèle a un budget mensuel, dont au plus 20 % sur 5 heures et 50 % sur une semaine. Un modèle épuisé n'empêche pas d'utiliser les autres.

Pour la clé : connectez-vous à la [console d'OpenCode](https://opencode.ai/console), abonnez-vous à Go, puis copiez votre clé d'API. Le point d'accès compatible OpenAI est `https://opencode.ai/inference/go/openai/v1`. Dans `config.toml` :

```toml
[backends.go]
url = "https://opencode.ai/inference/go/openai"
api_key = "${OPENCODE_GO_API_KEY}"
```

Les modèles apparaissent alors sous le préfixe `go/` : `go/glm-5.3-flash`, `go/kimi-k3`, `go/deepseek-v4.1-flash`…

::: warning Un en-tête de session obligatoire
OpenCode Go refuse une requête qui n'a pas d'en-tête `x-opencode-session` (erreur `MissingSessionID`) : il s'en sert pour garder une même conversation sur le même serveur. OpenCode l'envoie de lui-même à chaque requête, et le proxy relaie les en-têtes du client : à travers le proxy, OpenCode fonctionne sans rien changer. Avec curl, en revanche, ajoutez-le vous-même :

```bash
curl -s "$LLM_PROXY_URL/v1/chat/completions" \
  -H "Authorization: Bearer $LLM_PROXY_API_KEY" \
  -H "x-opencode-session: essai-curl" \
  -H "Content-Type: application/json" \
  -d '{"model": "go/glm-5.3-flash", "messages": [{"role": "user", "content": "Réponds uniquement par le mot OK."}]}' \
  | jq -r '.choices[0].message.content'
```
:::

::: danger Un abonnement personnel
OpenCode Go est un abonnement individuel (l'offre Go Teams existe pour les équipes, avec une limite par membre). Gardez-le pour vous : pas de clé de binôme sur un proxy qui utilise votre abonnement Go.
:::

### Et les autres ?

Tout fournisseur compatible OpenAI se branche avec une table `[backends.<nom>]` : un modèle qui tourne sur votre propre PC avec [llama.cpp](https://github.com/ggml-org/llama.cpp) ou [Ollama](https://ollama.com/), l'API Albert de l'État, une nouvelle offre gratuite… Pour un serveur qui tourne sur votre machine hôte, l'adresse vue depuis le conteneur est `http://host.docker.internal:<port>` (sous Linux, ajoutez `extra_hosts: ["host.docker.internal:host-gateway"]` au service dans l'override).

Une seule condition : l'adresse doit se terminer juste avant `/v1`, puisque le proxy ajoute lui-même `/v1/chat/completions`.

::: details Question : pourquoi Gemini ne se branche-t-il pas de cette façon ?
L'API de Google AI Studio est bien compatible OpenAI, mais son point d'accès est `https://generativelanguage.googleapis.com/v1beta/openai/` : le chemin ne se termine pas par `/v1`. Avec `url = "https://generativelanguage.googleapis.com/v1beta/openai"`, le proxy appellerait `…/v1beta/openai/v1/chat/completions`, qui n'existe pas. C'est la limite de la règle « une adresse + `/v1/…` » : il faudrait un petit relais de plus, ou passer par OpenRouter, qui sert aussi les modèles Gemini.
:::

### Les brancher

Pour chaque fournisseur ajouté, les trois mêmes gestes que pour NVIDIA et AMD :

1. sa clé dans `.env` ;
2. la même variable transmise au conteneur, dans l'override ;
3. sa table `[backends.<nom>]` dans `data/config.toml`.

Par exemple, avec OpenRouter, Groq, Mistral et OpenCode Go :

```ini
# .env
OPENROUTER_API_KEY=sk-or-…
GROQ_API_KEY=gsk_…
MISTRAL_API_KEY=…
OPENCODE_GO_API_KEY=…
```

```yaml
# docker-compose.override.yml
services:
  albert-proxy:
    image: ghcr.io/c4software/llm-proxy:latest
    environment:
      NVIDIA_API_KEY: "${NVIDIA_API_KEY}"
      AMD_API_KEY: "${AMD_API_KEY}"
      OPENROUTER_API_KEY: "${OPENROUTER_API_KEY}"
      GROQ_API_KEY: "${GROQ_API_KEY}"
      MISTRAL_API_KEY: "${MISTRAL_API_KEY}"
      OPENCODE_GO_API_KEY: "${OPENCODE_GO_API_KEY}"
```

Puis `docker compose up -d` et un coup d'œil au journal : une ligne `backend … clé : injectée` par fournisseur. Ajoutez enfin les modèles voulus dans votre `opencode.json` (`openrouter/nvidia/nemotron-3.5-lightning:free`, `groq/openai/gpt-oss-120b`…), comme les autres. [La page d'installation du proxy](#generer-sa-configuration), plus bas, écrit ces trois fichiers pour la combinaison de votre choix.

::: tip Point de contrôle
Vérifiez avec `/v1/models` que chacun de vos préfixes est là, puis posez la question « OK » à un modèle de chaque fournisseur (avec l'en-tête `x-opencode-session` pour `go/`).
:::

::: details Question : quel fournisseur choisir pour quelle tâche ?
Il n'y a pas de réponse unique, mais quelques repères.

Pour apprendre et expérimenter, les offres gratuites (NVIDIA, AMD, OpenRouter `:free`, Groq, Mistral) suffisent, à condition d'accepter leurs limites et de lire leurs conditions sur les données. Sur une session de travail longue, des centaines de requêtes, les 50 requêtes par jour d'OpenRouter et les 30 jours d'AMD ne tiennent pas : il faut combiner plusieurs offres gratuites, ou prendre un abonnement comme Go. Si c'est la vitesse qui compte, Groq, parce qu'un agent qui attend moins à chaque tour finit plus vite. Pour du code qui ne doit pas sortir, aucun de ces fournisseurs : un modèle sur votre propre machine, derrière le même proxy.

Changer d'avis ne coûte de toute façon qu'un changement de nom de modèle.
:::

## Le tableau de bord

llm-proxy a sa propre interface web. Ouvrez [http://localhost:8000/ui](http://localhost:8000/ui) dans votre navigateur.

::: details Comment les captures de cette partie ont-elles été faites ?
Pour ne pas consommer de quota, elles ont été prises avec des backends simulés, qui imitent les catalogues de NVIDIA, d'AMD, d'OpenCode Go et d'OpenRouter et répondent par une phrase écrite à l'avance (ou « OK »). Le proxy, son interface, la configuration, les requêtes d'OpenCode et de curl et les compteurs sont réels. Les captures de la configuration viennent d'un proxy déclaré avec les vraies adresses des fournisseurs, mais coupé du réseau. Les chiffres de votre tableau de bord seront donc différents, mais pas les ordres de grandeur.
:::

### Se connecter

La page demande une clé : donnez celle du proxy (la valeur de `PROXY_API_KEY`).

![La page de connexion de llm-proxy : un champ « Clé du proxy » et un bouton « Entrer », avec l'explication que la clé reste dans un cookie de ce navigateur, illisible par la page, et que l'on ne verra que ses propres statistiques et conversations](./res/proxy_ui_connexion.png)

La clé n'apparaît jamais dans l'adresse de la page. Elle est vérifiée une fois, puis le navigateur garde une session qui n'en contient qu'un condensé. Chaque clé ne voit que ses propres statistiques, ce qui permet d'en donner une à chacun sans dévoiler la consommation des autres.

### Les statistiques

Après quelques requêtes avec OpenCode et curl, la vue **Statistiques** ressemble à ceci :

![Le tableau de bord de llm-proxy, vue Statistiques : 37 requêtes, 91 140 tokens (91 103 en entrée, 37 en sortie), 8 modèles actifs répartis entre amd (14 requêtes), go (12), nvidia (3) et openrouter (8), 0 erreur ; le graphique du trafic empilé par modèle, la répartition des tokens, et le tableau par modèle : amd/DeepSeek-V4.1-Flash, 6 requêtes faites avec curl, 19 tokens en moyenne ; amd/Gemma-4-31B-IT, 8 requêtes d'OpenCode, 5 557 tokens en moyenne ; go/glm-5.3-flash, go/kimi-k3, nvidia/nvidia/nemotron-3.5-lightning-30b-a3b (5 563 en moyenne, OpenCode), nvidia/qwen/qwen3.8-coder et les modèles openrouter/…:free (19 en moyenne, curl). En bas du menu, les icônes Statistiques, Usage, Configuration et thème](./res/proxy_tableau_de_bord.png)

Je vous laisse observer le tableau **Par modèle**, puis répondre :

1. Les requêtes faites avec curl coûtent quelques dizaines de tokens. Combien coûte, en moyenne, une requête d'OpenCode, pour la même question « Réponds uniquement par le mot OK. » ?
2. D'où vient la différence ?
3. Avec 20 requêtes par minute chez AMD, combien de tours de boucle un agent peut-il faire par minute ? Est-ce que ça suffit pour la tâche du [TP sur l'utilisation](./utilisation.md) ? Et avec les 50 requêtes par jour d'OpenRouter ?

::: details Voir les réponses
1. Autour de 5 500 tokens d'entrée par requête dans notre capture (`Moy./req` de `amd/Gemma-4-31B-IT`, que seul OpenCode a utilisé), contre une vingtaine pour curl (`amd/DeepSeek-V4.1-Flash`).
2. OpenCode envoie, à chaque requête, son prompt système et la description de ses outils, avant même votre question : c'est [ce qu'un agent envoie vraiment](./principe.md#ce-qu-un-agent-envoie-vraiment), vu dans le TP sur le principe.
3. 20 tours de boucle par minute au maximum, une lecture de fichier ou un lancement de tests par tour. Pour une tâche qui demande 30 à 50 tours, comptez plusieurs minutes, et des erreurs `429` si l'agent va plus vite que la limite. Dans notre configuration, le proxy relaie ces erreurs et c'est l'agent qui attend et réessaie ; avec des [quotas déclarés](#respecter-les-limites-des-fournisseurs), c'est le proxy qui fait attendre la requête. Avec 50 requêtes par jour, une seule tâche de ce genre épuise la journée.
:::

### L'usage

La vue **Usage**, à côté de Statistiques (les icônes en bas du menu), résume la consommation de la clé connectée : sa part du partage équitable, s'il est réglé, en jauge, ses tokens des sept derniers jours et, par modèle, l'entrée, l'entrée servie depuis le cache et la sortie. Elle se met à jour seule toutes les 30 secondes.

![La vue Usage et limites : la part équitable utilisée à 46 % ; les 7 derniers jours, dont aujourd'hui 91 140 tokens et 37 requêtes ; le tableau par modèle avec l'entrée, le cache et la sortie, amd/Gemma-4-31B-IT en tête avec 44 444 tokens d'entrée](./res/proxy_ui_usage.png)

### Le chat

Le tableau de bord a aussi un chat, pour discuter avec n'importe quel modèle du proxy sans installer d'agent. Il est désactivé par défaut, parce qu'il dépense des tokens au nom de la clé connectée. Pour l'ouvrir, ajoutez dans `data/config.toml` :

```toml
[ui]
chat = true
```

puis `docker compose restart albert-proxy`. Choisissez un modèle en haut, et posez votre question :

![Le chat de llm-proxy : en haut, le modèle Gemma-4-31B-IT choisi dans la liste, suivi des boutons Incognito, Terminal et Réglages ; la question « Bonjour ! Qui es-tu, et par où est passée ma question ? » ; la réponse, sous laquelle s'affichent le modèle amd/Gemma-4-31B-IT, 3 485 tokens en entrée et 52 en sortie, la durée (0,7 s) et les boutons Copier, Écouter et Régénérer ; en bas, le champ du message, les outils (5) et le niveau de réflexion ; à gauche, la conversation dans la liste des conversations](./res/proxy_ui_chat.png)

Sous chaque réponse, le chat affiche le modèle, les tokens consommés et la durée : de quoi comparer les fournisseurs sur une même question. Les conversations sont gardées par le proxy, dans `data/`, sauf en mode **Incognito**.

::: warning Ce que voit l'administrateur
Contrairement aux requêtes de vos agents, dont le proxy ne garde que des compteurs, les conversations du chat sont conservées, dans une base SQLite de `data/` (sauf en Incognito). Dans votre proxy, c'est votre disque ; sur le proxy de la classe, c'est le serveur de votre enseignant. La règle reste celle du [TP sur les limites](./limites.md#vos-donnees-partent-chez-un-tiers).
:::

### La configuration

L'onglet **Configuration → Proxy** présente toute la configuration en vigueur, section par section. Par exemple, les fournisseurs déclarés (quatre dans notre capture) :

![Configuration, onglet Proxy, section Backends : quatre backends, chacun avec son nom (le préfixe) et son adresse : nvidia sur https://integrate.api.nvidia.com, amd sur https://api.tokenlab.amd.com, go sur https://opencode.ai/inference/go/openai, openrouter sur https://openrouter.ai/api ; pour chacun, le protocole OpenAI et les cases « clé d'API » et « partage équitable » cochées, la case « quotas » cochée pour amd seulement ; en bas, un bouton « Ajouter un backend » et une liste « Ajouter un fournisseur connu… »](./res/proxy_ui_backends.png)

Et la section **.env** liste les variables que votre configuration attend, sans jamais afficher leur valeur :

![Configuration, onglet Proxy, section .env : « Les secrets que le TOML référence par ${VAR} : à côté du docker-compose.yml, jamais dans le dépôt » ; la liste PROXY_API_KEY, NVIDIA_API_KEY, AMD_API_KEY, OPENCODE_GO_API_KEY et OPENROUTER_API_KEY, toutes sans valeur](./res/proxy_ui_env.png)

::: tip Que se passe-t-il derrière ?
Cette page n'écrit rien sur le proxy. Elle part de la configuration en vigueur, vous laisse la modifier, la vérifier (bouton **Vérifier**, qui détecte une faute de frappe dans un nom de réglage), puis télécharger le nouveau `config.toml`, et il ne reste qu'à remplacer `data/config.toml` et redémarrer. Une page web capable de réécrire la configuration d'un serveur serait une cible intéressante, c'est pour ça que le proxy s'en abstient.
:::

## Pour aller plus loin

### Partager le proxy avec un binôme

`api_keys` est une liste : une clé par personne. Ajoutez une variable `BINOME_API_KEY` dans `.env` (avec une nouvelle clé générée), transmettez-la dans `docker-compose.override.yml`, puis :

```toml
[proxy]
api_keys = ["${PROXY_API_KEY}", "${BINOME_API_KEY}"]
```

Chaque clé a ses propres statistiques dans le tableau de bord, et retirer la clé de votre binôme ne change rien pour vous.

Dans le tableau de bord, la section **Accès** de **Configuration → Proxy** fait la même chose : **Ajouter une clé** donne une ligne de plus (le nom de la variable, la valeur restant dans le `.env`), puis **Télécharger config.toml**.

![Configuration, onglet Proxy, section Accès : « Une clé par personne : chacune a ses statistiques, sa mémoire, ses conversations », une ligne PROXY_API_KEY dont la valeur reste dans le .env, et un bouton « Ajouter une clé » ; au-dessus, la barre Réinitialiser, Vérifier, Recharger, Copier et Télécharger config.toml](./res/proxy_ui_acces.png)

Mais vous partagez alors vos limites : 20 requêtes par minute chez AMD pour deux agents. Pour qu'un agent qui boucle ne prenne pas tout, réglez le [partage équitable](./limites.md#cout-et-quotas) vu dans le TP sur les limites (la brique 4, « la porte »), comme sur le proxy de la classe :

```toml
[fair_share]
# Tokens (entrée + sortie) par heure glissante et par clé. 0 = aucune limite.
tokens_per_hour = 200000
```

![Configuration, onglet Proxy, section Partage équitable : « Une part de tokens par client sur une heure glissante : au-delà, ses requêtes attendent, rien n'est refusé », la part par défaut réglée à 200000 tokens par heure, et les routes exemptées (/embeddings, /rerank, /audio/transcriptions, /ocr)](./res/proxy_ui_partage.png)

Voir [la documentation du partage équitable](https://github.com/c4software/llm-proxy/blob/master/docs/tableau-de-bord.md#partage-équitable).

::: warning Lisez les conditions des fournisseurs
Votre clé NVIDIA ou AMD est attachée à votre compte : c'est vous qui répondez de ce qui passe par elle. Avant de la partager, même à travers un proxy, lisez les conditions d'utilisation du fournisseur. Et ne publiez jamais votre proxy sur Internet : un proxy ouvert, ou mal protégé, c'est une clé offerte à tout le monde.
:::

### Respecter les limites des fournisseurs

Sans réglage, le proxy envoie chaque requête tout de suite : au-delà de 20 requêtes par minute, AMD répond `429` et c'est à l'agent de réessayer. Avec `quotas = true`, le proxy tient les compteurs lui-même (fenêtres d'une minute et d'un jour) et fait attendre une requête qui dépasserait la limite, au lieu de la laisser se faire refuser. C'est de nouveau la porte, la brique 4.

Les limites se déclarent par règles, dans la table du fournisseur :

```toml
[backends.amd]
url = "https://api.tokenlab.amd.com"
api_key = "${AMD_API_KEY}"
quotas = true

# Tous les modèles AMD partagent ce compteur.
[[backends.amd.limits]]
models = ["*"]
rpm = 20       # requêtes par minute ; aussi tpm, rpd, tpd (tokens, par jour)
```

Le proxy n'utilise que 90 % de chaque limite, par prudence (`[quotas].margin`). Groq et Mistral annoncent leurs limites dans les en-têtes de leurs réponses : avec `quotas = true`, le proxy les lit et s'y tient, sans règle à écrire. Une requête qui attendrait plus de 15 minutes (quota du jour épuisé) reçoit finalement un `429` du proxy.

Au démarrage, le journal l'indique (`quotas (limiteur)` au lieu de `sans quota, contacté à la demande`), et **Configuration → Quotas** montre où en est chaque compteur. Voir [la documentation des quotas](https://github.com/c4software/llm-proxy/blob/master/docs/configuration.md#quotas).

### Les autres agents

Le proxy parle aussi l'API Anthropic (Claude Code) et l'API Responses (Codex), en les traduisant. Elles sont désactivées dans notre configuration minimale : voir `[anthropic]` et `[responses]` dans `data/config.example.toml`. L'onglet **Configuration → Clients** du tableau de bord génère ensuite la configuration de Claude Code, de Codex ou de pi.

## Générer sa configuration

Vous avez écrit chaque fichier à la main, il le fallait une fois pour savoir qui lit quoi. Pour une nouvelle installation, le proxy s'en charge : démarré sans `data/config.toml`, il n'ouvre pas son API (elle répond `503 setup_required`) et son tableau de bord, sur [http://localhost:8000/ui](http://localhost:8000/ui), affiche une page d'installation.

Pour l'essayer sur votre installation, mettez votre configuration de côté, puis redémarrez :

```bash
mv data/config.toml data/config.toml.manuel
docker compose up -d --force-recreate albert-proxy
```

Cochez vos fournisseurs et vos options : la page écrit le `.env`, `data/config.toml` et le `docker-compose.override.yml`, avec *Copier* et *Télécharger*. Posez-les, complétez les clés des fournisseurs dans le `.env`, puis `docker compose up -d`.

La page ne fait rien que vous n'ayez vu dans ce TP. Notez seulement que :

- la clé du proxy (et celle du binôme, `PROXY_API_KEY_2`) est tirée au hasard par votre navigateur ; rien n'est envoyé au proxy ni écrit par lui ;
- le `.env` liste les variables de chaque fournisseur coché, mais sans leur valeur : vos clés NVIDIA, AMD… ne doivent pas transiter par une page web, même celle-ci ;
- chaque variable du `.env` que le `docker-compose.yml` ne transmet pas apparaît dans l'override : c'est le piège de [la transmission au conteneur](#transmettre-les-cles-au-conteneur), réglé d'avance ;
- avec Claude Code et Codex, toutes les demandes de Claude Code (qui envoie des noms de modèles Claude) partent vers le modèle par défaut, grâce à `default` dans `[anthropic.model_map]` ;
- la configuration d'OpenCode n'y est pas : une fois le proxy configuré, **Configuration → Clients** donne le plugin `llm-proxy.ts`, qui lit les modèles réellement servis.

Le proxy configuré, **Configuration → Proxy** fait la même chose sur votre configuration : *Ajouter un fournisseur connu* dans la section Backends, puis les sections `.env` et **Override Docker**.

::: tip Point de contrôle
Après avoir posé vos fichiers : `docker compose up -d`, puis le journal. Autant de lignes `backend … clé : injectée` que de fournisseurs cochés, et `auth proxy ACTIVE`, avec deux clés si vous avez coché le binôme.
:::

## Arrêter et nettoyer

```bash
docker compose down        # arrête le proxy ; data/ (configuration et statistiques) est gardé
docker compose up -d       # le relance
```

Pour passer à une nouvelle version du proxy :

```bash
git pull                   # le docker-compose.yml et l'exemple de configuration
docker compose pull        # la dernière image publiée
docker compose up -d       # recrée le conteneur ; data/ est gardé
```

Pensez aussi à révoquer vos clés NVIDIA et AMD sur leurs sites quand vous n'en avez plus besoin : une clé qui ne sert plus est une clé qui peut encore fuir.

## Conclusion

Dans ce TP bonus, vous avez changé de côté :

- un proxy met plusieurs fournisseurs derrière une seule adresse (NVIDIA, AMD, OpenRouter, Groq, Mistral, OpenCode Go…), et le préfixe du modèle choisit lequel ;
- chaque requête traverse les mêmes briques, authentification, surface, routage, porte, relais, puis le robinet qui compte les tokens. Pour lire une erreur, cherchez la brique qui l'a produite ;
- chaque offre a ses limites (requêtes par minute, par jour, durée, budget) et ses conditions sur vos données, à comparer avant de choisir ;
- les clés des fournisseurs restent dans un `.env` ignoré par Git, la configuration ne contient que des `${VAR}`, et une variable n'entre dans un conteneur que si le service la demande ;
- un proxy sans `api_keys` est ouvert à tous : c'est la première ligne à écrire ;
- vos agents ne connaissent qu'une adresse et une clé, changer de fournisseur ne les concerne plus ;
- le tableau de bord donne les statistiques de chaque clé, un chat pour essayer les modèles, et la configuration complète, sans jamais l'écrire lui-même ;
- c'est là aussi qu'on voit ce que coûte un agent : des milliers de tokens par tour, avant même votre question.

Le proxy de la classe fait la même chose, à une autre échelle (des comptes, une clé par étudiant, du partage équitable). Vous savez désormais ce que son administrateur peut voir et ce qu'il ne voit pas, relisez [ce que le proxy ne protège pas](./limites.md#vos-donnees-partent-chez-un-tiers) là-dessus.

👋 Si vous avez des questions, n'hésitez pas.
