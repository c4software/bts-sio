---
description: "Le développement agentique, MCP : brancher un agent sur des outils externes. Comprendre le protocole (client, serveur, tools/list, tools/call), créer son jeton sur sio-bdd, interroger le serveur MCP de la section à la main avec curl puis depuis OpenCode, et encadrer ce que l'agent a le droit de faire avec vos bases."
---

# Le développement agentique : utiliser le MCP de SIO-BDD

::: details Sommaire
[[toc]]
:::

Dans [le TP sur le principe](./principe.md#les-outils), vous avez vu qu'un agent ne sait faire que ce que ses outils lui permettent : lire un fichier, le modifier, lancer une commande. Ces outils sont livrés avec l'agent. Pour qu'il crée une base de données sur le serveur de la section, il faudrait lui écrire un nouvel outil. Et il faudrait recommencer pour chaque agent : OpenCode, Claude Code, Codex, pi.

**MCP** (*Model Context Protocol*) évite ce travail. C'est un protocole commun, qui permet de brancher les mêmes outils sur n'importe quel agent. Le site de gestion des bases de la section, [sio-bdd](http://bdd.dombtsig.local), propose un serveur MCP. Dans ce TP, vous allez créer votre jeton, interroger le serveur à la main, puis le brancher dans OpenCode pour gérer vos bases en langage naturel.

Dans [le TP suivant](./mcp-laravel.md), ce sera à vous d'écrire un serveur MCP, en Laravel.

## Prérequis

- Le [TP sur l'utilisation](./utilisation.md) : OpenCode installé et au moins un modèle qui répond.
- Un compte sur [sio-bdd](http://bdd.dombtsig.local) (vos identifiants du lycée).
- Un poste sur le réseau de la section, le serveur n'est pas joignable depuis l'extérieur.
- `curl` et `jq` (déjà présents dans la [dev-box](/cheatsheets/dev-box/)).

## Objectifs

À la fin de ce TP vous saurez :

- expliquer ce qu'est MCP, et la différence entre un client et un serveur MCP ;
- lire les échanges entre un agent et un serveur MCP (`initialize`, `tools/list`, `tools/call`) ;
- créer, utiliser et révoquer un jeton d'accès personnel ;
- brancher un serveur MCP distant dans OpenCode et vérifier qu'il est connecté ;
- encadrer les outils d'un serveur MCP avec des permissions.

## MCP, c'est quoi ?

MCP est un protocole ouvert, publié par Anthropic fin 2024. La plupart des agents et des éditeurs l'ont adopté depuis ([la spécification](https://modelcontextprotocol.io/)). Il définit deux rôles :

- le **serveur MCP** propose des outils (et parfois des données ou des modèles de demandes). C'est un programme à part, par exemple le site sio-bdd, une documentation, GitLab ou un navigateur ;
- le **client MCP** est intégré à l'agent. Il se connecte aux serveurs que vous avez déclarés, récupère la liste de leurs outils et les appelle quand le modèle le demande.

![À gauche le modèle, qui choisit l'outil et ses arguments mais n'exécute rien. Au centre l'agent OpenCode, avec ses outils intégrés (read, edit, write, grep, shell, webfetch, fournis avec l'agent) et son client MCP, qui se connecte aux serveurs déclarés dans opencode.json, récupère leurs outils et les appelle à la demande. À droite trois serveurs MCP : sio-bdd de la section (bdd.dombtsig.local/mcp : vos bases, vos comptes, vos domaines .etud), votre boutique Laravel (localhost:8000/mcp, le TP suivant), et d'autres serveurs (une documentation, GitLab, un navigateur, un agenda). Entre le client et les serveurs : MCP, du JSON-RPC sur HTTP, ou stdio en local](./res/mcp_principe.svg)

Pour le modèle, rien ne change. Un outil MCP ressemble à `read` ou à `shell` : il a un nom, une description et des paramètres. Le modèle demande un appel, et l'agent l'exécute en passant par le serveur.

::: tip Comparaison
On compare souvent MCP à l'USB. Avant, chaque agent devait écrire sa propre intégration pour chaque service. Avec MCP, un service écrit son serveur une seule fois, et tous les agents compatibles peuvent s'en servir.
:::

Questions :

- Un serveur MCP peut-il faire quelque chose que l'agent ne pourrait pas faire seul avec `shell` et `curl` ?
- Si vous changez de modèle (passer de DeepSeek à Nemotron, par exemple), faut-il modifier le serveur MCP ?

::: details Réponse

- Techniquement, non. Un agent avec `shell` peut appeler n'importe quelle API web. Mais il devrait deviner l'API (les adresses, les paramètres, l'authentification), et vous devriez lui donner des droits très larges. Le serveur MCP, lui, décrit ses outils. Il connaît les règles métier mieux que le modèle (le préfixe de vos bases, par exemple). Et vous pouvez autoriser les outils un par un.
- Non. Le serveur parle au client MCP de l'agent, jamais au modèle. L'agent se charge de traduire les outils dans le format de l'API du modèle (celui que vous avez vu dans [le TP sur le principe](./principe.md#trois-api-pour-la-meme-chose)).
:::

## Le protocole en bref

Les messages MCP sont du **JSON-RPC 2.0**. Chaque message est un objet JSON avec un `method` (ce que l'on demande), des `params`, et un `id` qui sert à retrouver la réponse. Un serveur distant les reçoit en `POST` sur une seule adresse, ici `http://bdd.dombtsig.local/mcp`. Il existe aussi des serveurs locaux : l'agent lance un programme et lui parle sur son entrée et sa sortie standard (`stdio`).

Ce schéma montre les échanges quand vous demandez à l'agent de créer une base :

![Diagramme de séquence entre le modèle, l'agent (client MCP) et sio-bdd (serveur MCP). Au démarrage de l'agent : 1. initialize avec l'en-tête Authorization: Bearer siobdd_… ; 2. le serveur répond son nom, sa version et ses instructions ; 3. tools/list ; 4. le serveur répond ses 7 outils, avec nom, description et paramètres. Puis vous demandez « Crée-moi une base tp_mcp » : 5. l'agent envoie au modèle votre demande et la description des outils ; 6. le modèle répond d'appeler create_database avec { "name": "tp_mcp" } ; 7. l'agent envoie tools/call create_database au serveur, qui retrouve eleve1 à partir du jeton, impose le préfixe et fait les mêmes contrôles que le site ; 8. le serveur répond { "database": "eleve1_tp_mcp" } ; 9. l'agent envoie le résultat de l'outil au modèle ; 10. le modèle répond « Base eleve1_tp_mcp créée. »](./res/mcp_echanges.svg)

Pour les outils, il y a trois méthodes à connaître :

| Méthode | Qui l'envoie | Ce qu'elle fait |
| --- | --- | --- |
| `initialize` | le client, au démarrage | présentation : version du protocole, nom du serveur, ses capacités et ses instructions |
| `tools/list` | le client, au démarrage | la liste des outils, chacun avec un nom, une description et ses paramètres en JSON Schema |
| `tools/call` | le client, quand le modèle le demande | exécute un outil avec ses arguments et renvoie le résultat |

Question :

- Aux étapes 5 et 9, l'agent envoie au modèle la description des outils, puis leurs résultats. Où partent ces données ?

::: details Réponse
Chez le fournisseur du modèle (OpenCode, NVIDIA, AMD, le proxy de la classe…), comme le reste du contexte. Ce que renvoie un outil MCP (la liste de vos bases, un mot de passe…) quitte donc le réseau de la section dès qu'il entre dans le contexte. Vous connaissez déjà cette limite : [« vos données partent chez un tiers »](./limites.md#vos-donnees-partent-chez-un-tiers). Nous en reparlons plus bas.
:::

## Le serveur MCP de la section

sio-bdd propose sept outils. Ils agissent avec vos droits et font les mêmes contrôles que le site. Par MCP, vous ne pouvez donc rien faire de plus que depuis la page web.

| Outil | Ce qu'il fait | Modifie quelque chose ? |
| --- | --- | --- |
| `whoami` | votre login, votre compte principal, les moteurs disponibles | non |
| `get_connection_info` | hôte, port, compte, **mot de passe** et chaîne de connexion d'un moteur | non |
| `list_databases` | les bases que vous gérez et celles partagées avec vous | non |
| `create_database` | crée une base (préfixée par votre login) | oui |
| `delete_database` | supprime une base que vous gérez, avec ses données | oui, **définitivement** |
| `list_accounts` | votre compte principal et vos comptes secondaires, sans mot de passe | non |
| `list_domains` | vos domaines `.etud` et leur adresse IP | non |

Chaque outil accepte un paramètre `engine` (`mysql`, `pgsql` ou `mongodb`). Si vous ne le donnez pas, c'est MySQL.

### Créer son jeton

Le serveur doit savoir qui l'appelle, et il ne va pas vous demander votre mot de passe du lycée. Il vous identifie par un **jeton** personnel, envoyé dans l'en-tête `Authorization` de chaque requête.

1. Connectez-vous sur [sio-bdd](http://bdd.dombtsig.local) et ouvrez la page **Comptes**.
2. En bas de la page, dépliez **Usage avancé**.
3. Cliquez sur **Générer un jeton**.

![La section « Usage avancé » de la page Comptes de sio-bdd, dépliée : le titre Accès MCP avec la date de création du jeton ; un rappel que le jeton est personnel et révocable ; l'adresse du serveur http://bdd.dombtsig.local/mcp et le jeton siobdd_… avec un bouton Copier chacun ; un encadré orange « Copiez ce jeton maintenant : il ne sera plus affiché » ; puis les commandes prêtes à copier pour ajouter le serveur dans Claude Code, OpenCode et Pi ; en bas les boutons Révoquer et Régénérer](./res/mcp_sio_jeton.png)

Le jeton n'est affiché qu'une seule fois. Le site n'en garde qu'une empreinte, comme pour un mot de passe. Si vous le perdez, générez-en un nouveau : l'ancien cesse aussitôt de fonctionner.

::: warning Le jeton donne vos droits
Une personne qui a votre jeton peut créer et supprimer vos bases, et lire leurs mots de passe. Ne le mettez jamais dans un fichier d'un projet (il finirait dans Git), dans un message ou sur une capture d'écran. En cas de doute, cliquez sur **Révoquer**.
:::

### Le tester à la main

Avant de confier le serveur à un agent, vous allez l'interroger vous-même, comme vous l'avez fait pour la boucle d'un agent dans [le TP sur le principe](./principe.md#a-vous-de-jouer-faire-tourner-la-boucle-a-la-main). Mettez le jeton dans une variable, pour ce terminal seulement :

```bash
export SIO_BDD_TOKEN="siobdd_…"   # le jeton copié sur la page
```

Demandez d'abord la liste des outils :

```bash
curl -s http://bdd.dombtsig.local/mcp \
  -H "Authorization: Bearer $SIO_BDD_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' \
  | jq -r '.result.tools[] | "\(.name) : \(.description)"'
```

```
whoami : Identité de l'utilisateur du jeton, son compte principal et les moteurs disponibles.
get_connection_info : Hôte, port, compte principal, mot de passe et chaîne de connexion pour se connecter au serveur d'un moteur.
list_databases : Bases accessibles par l'utilisateur sur un moteur : celles qu'il gère et celles partagées avec lui, avec son niveau d'accès.
create_database : Crée une base dont l'utilisateur est gestionnaire. Le nom est préfixé par « eleve1_ » ; les caractères autres que lettres, chiffres et _ deviennent _.
delete_database : Supprime définitivement une base gérée par l'utilisateur (nom complet, préfixe compris), avec toutes ses données.
list_accounts : Compte principal et comptes secondaires de l'utilisateur (communs à tous les moteurs), sans les mots de passe.
list_domains : Domaines .etud de l'utilisateur et l'adresse IP de chacun.
```

Le modèle lira ces descriptions, telles quelles, pour choisir un outil. Appelez-en un :

```bash
curl -s http://bdd.dombtsig.local/mcp \
  -H "Authorization: Bearer $SIO_BDD_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"whoami","arguments":{}}}' \
  | jq '.result.structuredContent'
```

```json
{
  "login": "eleve1",
  "mainAccount": "eleve1",
  "databasePrefix": "eleve1_",
  "engines": [
    { "id": "mysql", "label": "MySQL" },
    { "id": "pgsql", "label": "PostgreSQL" },
    { "id": "mongodb", "label": "MongoDB" }
  ],
  "defaultEngine": "mysql"
}
```

Puis recommencez sans l'en-tête `Authorization` :

```
{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"Jeton absent ou invalide : créez-en un sur la page Comptes de sio-bdd."}}
```

C'est à vous de jouer ! Avec `curl`, et en vous aidant de la liste des outils :

1. créez une base `essai_curl` sur PostgreSQL (`"arguments":{"name":"essai_curl","engine":"pgsql"}`) ;
2. vérifiez qu'elle apparaît dans `list_databases`, et sur la page **Bases** du site (pensez à basculer sur PostgreSQL) ;
3. supprimez-la avec `delete_database`. Attention, il attend le nom complet, préfixe compris.

::: tip Que se passe-t-il derrière ?
Le serveur retrouve votre login à partir du jeton, puis il appelle le même code que la page web. Le préfixe est donc imposé, et le serveur vérifie que vous êtes gestionnaire de la base avant de la supprimer. Chaque création et chaque suppression est notée dans le journal du site, avec la mention « via MCP ».
:::

## Brancher le serveur dans OpenCode

### Ajouter le serveur

La page **Comptes** vous donne la commande toute prête, avec votre jeton dedans. Copiez la ligne **Ajout dans OpenCode** et lancez-la dans un terminal :

```bash
opencode mcp add sio-bdd --global --url http://bdd.dombtsig.local/mcp --header "Authorization=Bearer siobdd_…"
```

L'option `--global` enregistre le serveur dans votre configuration personnelle, `~/.config/opencode/opencode.json`, et pas dans le dossier du projet. Le jeton ne risque donc pas de partir dans Git, et le serveur est disponible dans tous vos projets. La commande y a ajouté ceci :

```json
{
  "mcp": {
    "servers": {
      "sio-bdd": {
        "type": "remote",
        "url": "http://bdd.dombtsig.local/mcp",
        "headers": {
          "Authorization": "Bearer siobdd_…"
        }
      }
    }
  }
}
```

Vérifiez qu'OpenCode arrive à se connecter :

```bash
opencode mcp list
```

```
✓ sio-bdd   connected
```

::: warning needs authentication ?
Si la ligne affiche `⚠ sio-bdd   needs authentication`, le serveur a refusé le jeton (erreur 401). Soit il est mal copié, soit vous en avez généré un autre depuis. Régénérez un jeton, relancez la commande `opencode mcp add` et vérifiez à nouveau.
:::

::: details Pour aller plus loin : le jeton dans une variable d'environnement
Vous pouvez éviter d'écrire le jeton dans le fichier, comme vous l'avez fait pour la clé du proxy dans [le TP sur l'utilisation](./utilisation.md#le-proxy-de-la-classe) :

```json
{
  "mcp": {
    "servers": {
      "sio-bdd": {
        "type": "remote",
        "url": "http://bdd.dombtsig.local/mcp",
        "oauth": false,
        "headers": {
          "Authorization": "Bearer {env:SIO_BDD_TOKEN}"
        }
      }
    }
  }
}
```

Ajoutez aussi `export SIO_BDD_TOKEN="siobdd_…"` dans votre `~/.bashrc`. La ligne `"oauth": false` indique à OpenCode que l'authentification passe par l'en-tête. Sans elle, il tente une connexion OAuth quand le serveur répond 401.

Un piège est apparu à la préparation de ce TP (OpenCode 2.5.1). Les connexions MCP sont faites par le service d'arrière-plan d'OpenCode, et il a démarré avant votre `export`. Il ne voit donc pas la variable, et `opencode mcp list` affiche `needs authentication`. Après avoir ajouté la variable, relancez le service :

```bash
opencode service restart
```

:::

::: tip Point de contrôle
`opencode mcp list` affiche `✓ sio-bdd   connected`.
:::

### Gérer ses bases en langage naturel

Créez un dossier de travail, placez-vous dedans, lancez `opencode` et demandez-lui :

> Crée-moi une base « tp_mcp » sur MySQL, puis donne-moi la liste de mes bases.

![Une session OpenCode dans le dossier ~/tp-mcp, avec le modèle DeepSeek V4.1 Flash Free. La demande « Crée-moi une base « tp_mcp » sur MySQL, puis donne-moi la liste de mes bases. », puis l'agent qui utilise ses outils (repliés : « 2 thoughts, 3 tools ») et répond que la base s'appelle eleve1_tp_mcp, le préfixe eleve1_ étant ajouté automatiquement. Un tableau liste les bases eleve1 et eleve1_tp_mcp, avec l'accès Gestionnaire pour les deux. En bas, la jauge de contexte : 5.9K (3 %)](./res/mcp_opencode_session.png)

Vérifiez sur la page **Bases** du site que la base est bien là. Vous n'avez pas parlé du préfixe. Le modèle l'a appris en lisant la description de l'outil `create_database`, et le serveur l'a imposé.

::: tip Que se passe-t-il derrière ?
Avec OpenCode 2.5, le modèle n'appelle pas les outils MCP un par un. Par défaut (c'est le *Code Mode*), OpenCode lui donne un seul outil, `execute`, dans lequel le modèle écrit un petit programme JavaScript. Il peut y chercher un outil avec `search()`, puis l'appeler sous la forme `tools["sio-bdd"].create_database({ name: "tp_mcp" })`. Dépliez la ligne « 3 tools » de la session pour voir le code écrit par le modèle.

Le modèle peut ainsi faire plusieurs appels dans un seul tour de boucle. Il y a moins d'allers-retours avec lui, donc moins de tokens.
:::

Questions, en essayant chaque fois dans OpenCode :

- Demandez « Quelle est ma chaîne de connexion PostgreSQL ? ». Quel outil l'agent appelle-t-il ? Avec quel argument ?
- Ce même outil renvoie votre mot de passe. Où se trouve ce mot de passe maintenant ?
- Demandez « Supprime la base tp_mcp ». L'agent vous a-t-il demandé votre accord avant de le faire ?

::: details Réponse

- `get_connection_info`, avec `engine` à `pgsql`. Le modèle l'a déduit de la description du paramètre `engine` (« Moteur visé »).
- Dans le contexte de la conversation, donc chez le fournisseur du modèle. Il est aussi dans l'historique des sessions d'OpenCode, sur votre disque. Pour le mot de passe de vos bases d'exercice, c'est acceptable. Pour une vraie base de production, un serveur MCP qui renvoie des mots de passe à un agent serait une mauvaise idée.
- Non. Par défaut, OpenCode autorise tout, outils MCP compris, et la base a été supprimée sans aucune question. Nous corrigeons ça dans la partie suivante.
:::

## Encadrer les outils : les permissions

Vous connaissez les permissions d'OpenCode depuis [le TP sur les limites](./limites.md#des-permissions-trop-larges). Elles s'appliquent aussi aux outils MCP. Chaque outil y porte le nom `<serveur>_<outil>`, par exemple `sio-bdd_delete_database` ou `sio-bdd_create_database`. Pour désigner tous les outils du serveur, on écrit `sio-bdd_*`.

Ajoutez ces règles dans `~/.config/opencode/opencode.json`, à côté de `mcp` :

```json
{
  "permissions": [
    { "action": "sio-bdd_*", "resource": "*", "effect": "allow" },
    { "action": "sio-bdd_create_database", "resource": "*", "effect": "ask" },
    { "action": "sio-bdd_delete_database", "resource": "*", "effect": "ask" }
  ]
}
```

La dernière règle qui correspond l'emporte. Ici, les lectures passent, alors que la création et la suppression attendent votre accord. Redemandez « Supprime la base tp_mcp » : cette fois, OpenCode attend votre réponse avant d'appeler l'outil.

::: tip Et en mode non interactif ?
Avec `opencode run "…"`, personne ne peut répondre. Un outil en `ask` est alors refusé d'office, et le journal l'indique : `permission requested: sio-bdd_delete_database (*); auto-rejecting`.
:::

Questions :

- Que change `"effect": "deny"` à la place de `"ask"` pour `sio-bdd_delete_database` ?
- Avec cette règle en `deny`, nous avons demandé à l'agent « Supprime la base eleve1_garder ». Il a répondu que le serveur n'exposait aucun outil de suppression… puis il a tenté de se connecter lui-même à MySQL, en Python, pour lancer un `DROP DATABASE`. Pourquoi n'y est-il pas arrivé ? Qu'est-ce qui l'aurait laissé faire ?

::: details Réponse

- L'outil disparaît. OpenCode ne le présente même plus au modèle, qui ne peut donc pas l'appeler.
- Il n'y est pas arrivé parce qu'aucun module Python pour MySQL (`pymysql`, `mysql.connector`) n'était installé sur le poste de test. Mais l'agent avait `shell`, et `get_connection_info` lui donne le mot de passe. Avec un client MySQL installé, rien ne l'arrêtait, et il proposait d'ailleurs d'en installer un. Une permission sur un outil ne protège pas des autres chemins. Vous l'avez déjà vu avec la règle `deny` sur `rm *` du [TP sur les limites](./limites.md#des-permissions-trop-larges) : gardez `shell` en `ask` par défaut, et lisez chaque commande avant d'accepter.
:::

## Les risques d'un serveur MCP

Avec un serveur MCP, l'agent peut faire plus de choses. Du texte qui ne vient pas de vous entre aussi dans son contexte. Les limites vues dans [le TP sur les limites](./limites.md) s'appliquent donc toutes :

- Vos données partent chez un tiers. Tout ce que renvoie un outil part chez le fournisseur du modèle, mots de passe compris.
- Les injections de prompt. Un résultat d'outil est du texte comme un autre, il peut donc contenir une consigne cachée. Elle peut se trouver dans la description d'un compte secondaire (que vous écrivez librement sur sio-bdd), dans le nom d'un domaine ou dans le contenu d'une table lue par l'agent.
- Des permissions trop larges. Un jeton donne tous vos droits, et un serveur MCP installé sans le lire peut faire tout ce que ses outils permettent.
- Les serveurs eux-mêmes. Un serveur MCP trouvé sur Internet est du code ou un service tiers. Ne branchez que des serveurs dont vous connaissez l'auteur, et lisez la liste de leurs outils (`tools/list`) avant de les autoriser.

Question :

- Vous avez fini de travailler sur vos bases pour aujourd'hui. Que faites-vous du jeton ?

::: details Réponse
Vous n'êtes pas obligé de le révoquer à chaque séance. Par contre, si vous ne comptez plus vous en servir, révoquez-le. Faites-le aussi au moindre doute (un `opencode.json` commité par erreur, un poste partagé, une capture d'écran publiée). Cela se passe sur la page **Comptes**, et tous les agents qui utilisent le jeton perdent l'accès immédiatement. La page affiche également la date de dernière utilisation du jeton, ce qui permet de repérer un usage que vous ne reconnaissez pas.
:::

## À vous de jouer

Vous démarrez le projet du prochain TP Laravel et il vous faut une base PostgreSQL. Passez uniquement par l'agent, en relisant chacune de ses actions :

1. faites créer une base `boutique` sur PostgreSQL ;
2. faites écrire dans un fichier `.env.local` les variables `DB_CONNECTION`, `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME` et `DB_PASSWORD` pour s'y connecter ;
3. vérifiez la connexion vous-même, avec DBeaver ou `psql` ;
4. faites lister vos domaines `.etud`.

Quelques règles à respecter :

- le dossier est un dépôt Git, et `.env.local` est dans le `.gitignore` **avant** que l'agent l'écrive (vérifiez avec `git status`) ;
- les outils qui modifient quelque chose restent en `ask` ;
- notez dans un fichier `JOURNAL.md` chaque outil appelé par l'agent et ce qu'il a renvoyé.

Le challenge, pour ceux qui ont fini : branchez sio-bdd dans un deuxième agent (Claude Code ou Pi, la page **Comptes** donne aussi leur commande), et comparez la façon dont chacun présente et appelle les outils.

## Conclusion

Dans ce TP, vous avez :

- découvert MCP, un protocole commun pour brancher des outils sur n'importe quel agent ;
- lu les échanges entre un client et un serveur (`initialize`, `tools/list`, `tools/call`), à la main avec `curl` ;
- créé un jeton sur sio-bdd, qui porte tous vos droits ;
- branché le serveur de la section dans OpenCode, et vérifié la connexion avec `opencode mcp list` ;
- encadré ses outils avec des permissions. Attention, une permission sur un outil ne ferme pas les autres chemins.

Dans [le TP suivant](./mcp-laravel.md), vous écrirez le serveur MCP d'une boutique en Laravel. Ce sera à vous de décider ce que l'agent a le droit de faire.

👋 Si vous avez des questions, n'hésitez pas.
