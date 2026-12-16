---
description: "Le développement agentique, créer un serveur MCP avec Laravel : installer laravel/mcp dans une boutique Laravel qui fonctionne déjà, écrire des outils (lecture, écriture, validation), les tester avec curl, OpenCode et PHPUnit, puis protéger le serveur par un jeton Sanctum et des permissions."
---

# Le développement agentique : créer un serveur MCP avec Laravel

::: details Sommaire
[[toc]]
:::

Dans [le TP précédent](./mcp.md), vous avez utilisé le serveur MCP de la section. Ses outils, leurs descriptions et ce qu'ils avaient le droit de faire avaient été décidés par quelqu'un d'autre. Cette fois, c'est vous qui écrivez le serveur. Vous partez de la **Boutique BTS**, un petit catalogue en Laravel qui fonctionne déjà, et vous lui ajoutez un serveur MCP. Un agent pourra consulter le catalogue. Une fois le serveur protégé, il pourra aussi mettre à jour le stock.

Laravel propose un paquet officiel pour cela : [laravel/mcp](https://github.com/laravel/mcp). Il s'occupe du protocole (JSON-RPC, `initialize`, `tools/list`…). Il vous reste à écrire les outils, avec ce que vous connaissez déjà de Laravel : Eloquent, la validation et Sanctum.

## Prérequis

- Le [TP sur le MCP de la section](./mcp.md) : ce qu'est un client, un serveur, `tools/list` et `tools/call`.
- Les bases de Laravel : [l'introduction](/tp/laravel/introduction.md) et [Eloquent](/tp/laravel/base_de_donnees.md). Les jetons Sanctum sont vus à la fin du [TP sur les API](/tp/laravel/api_produit.md#aller-plus-loin-securiser-l-api-avec-sanctum), mais tout ce qu'il faut est redonné ici.
- PHP 8.3 ou plus récent avec l'extension `pdo_sqlite`, et Composer (tout est dans la [dev-box](/cheatsheets/dev-box/)).
- OpenCode, branché sur un modèle qui répond (voir [le TP sur l'utilisation](./utilisation.md)).

## Objectifs

À la fin de ce TP vous saurez :

- ajouter un serveur MCP à un projet Laravel avec `laravel/mcp` ;
- écrire un outil : sa description, ses paramètres et son traitement ;
- valider les arguments envoyés par l'agent, et lui renvoyer des erreurs qu'il comprend ;
- tester un serveur MCP avec `curl`, avec OpenCode et avec PHPUnit ;
- protéger un serveur par un jeton Sanctum, et limiter ce que l'agent peut faire sans vous demander.

## Le projet de départ : la Boutique BTS

[Téléchargez le projet de départ](/demo/agentic/bts-boutique.zip), décompressez-le, puis installez-le :

```bash
cd bts-boutique
composer install
cp .env.example .env
php artisan key:generate
php artisan migrate --seed     # répondez « yes » s'il propose de créer database.sqlite
php artisan serve
```

Ouvrez [http://localhost:8000](http://localhost:8000) :

![La Boutique BTS : un bandeau bleu avec le titre et un champ de recherche, puis « 12 produit(s) » et une grille de cartes produit. Chaque carte affiche la catégorie (Carte, Périphérique, Réseau, Stockage), le nom, une phrase de description, le prix (Arduino Uno R4 25,90 €, Raspberry Pi 5 84,90 €…) et une pastille de stock : verte (22 en stock), orange sous 10 (9 en stock) ou rouge (Rupture) pour le casque audio USB et la carte microSD](./res/mcp_laravel_catalogue.png)

Lancez aussi les tests, ils doivent tous passer :

```bash
php artisan test
```

```
   PASS  Tests\Unit\ProduitTest
  ✓ le prix est affiche en euros

   PASS  Tests\Feature\CatalogueTest
  ✓ le catalogue affiche les produits
  ✓ la recherche filtre par nom

  Tests:    3 passed (6 assertions)
```

Avant d'ajouter quoi que ce soit, lisez le code. Il est court : la migration `database/migrations/…_create_produits_table.php`, le modèle `app/Models/Produit.php`, le contrôleur `app/Http/Controllers/ProduitController.php` et la vue `resources/views/produits/index.blade.php`. Le seeder `database/seeders/DatabaseSeeder.php` crée aussi le compte du gérant de la boutique (`gerant@bts.local`, mot de passe `password`).

Questions :

- En quelle unité est stocké le prix d'un produit ? Pourquoi ?
- Où se trouve la requête qui filtre les produits selon la recherche ?

::: details Réponse
- En centimes (`1290` pour 12,90 €), dans une colonne entière, pour éviter les erreurs d'arrondi des nombres à virgule. Vous avez déjà rencontré cette règle sur le panier du [TP sur l'utilisation](./utilisation.md#le-projet-la-boutique-bts). La méthode `prixFormate()` du modèle s'occupe de l'affichage.
- Dans `ProduitController::index()` : un `when()` ajoute le `where('nom', 'like', …)` seulement si le paramètre `q` n'est pas vide.
:::

Faites un premier commit avant de commencer :

```bash
git init
git add .
git commit -m "Point de départ : la Boutique BTS"
```

## Ce que nous allons construire

Le site web ne change pas. Nous ajoutons une route `/mcp` qui reçoit les messages des agents. Elle les confie à un **serveur MCP** : c'est une classe qui liste les outils. Chaque outil est lui aussi une classe, et il utilise le même modèle `Produit` que le site.

![Le trajet d'un appel dans l'application. OpenCode (ou tout client MCP) envoie POST /mcp avec l'en-tête Bearer 1|aB3x…. Dans l'application Laravel bts-boutique : routes/ai.php déclare Mcp::web('/mcp', BoutiqueServer::class) ; le middleware auth:sanctum (en vert, la protection) vérifie que le jeton existe et fournit $request->user() ; BoutiqueServer répond à initialize et tools/list et confie tools/call à l'outil ; les outils d'app/Mcp/Tools (ListerProduits et VoirProduit en lecture avec #[IsReadOnly], ModifierStock en écriture validée par $request->validate(), chacun avec une description, schema() et handle()) utilisent le modèle Eloquent Produit, le même que le site web, sur SQLite. En rouge pointillé : sans jeton ou avec un jeton révoqué, l'appel est refusé avec une erreur 401](./res/mcp_laravel_trajet.svg)

Nous commençons par un serveur ouvert, en lecture seule, pour voir le principe. Nous ajouterons ensuite un outil qui écrit, et il faudra alors protéger le serveur.

## Installer laravel/mcp

```bash
composer require laravel/mcp
php artisan vendor:publish --tag=ai-routes
```

La seconde commande crée `routes/ai.php`. C'est un fichier de routes réservé aux serveurs MCP, et le paquet le charge automatiquement. Pour l'instant, il ne contient qu'un exemple en commentaire.

::: tip Pourquoi un fichier de routes à part ?
Les routes de `routes/web.php` passent par le groupe de middlewares `web` : session, cookies, protection CSRF. Un agent n'a ni session ni formulaire, il envoie un jeton dans un en-tête. Les routes de `routes/ai.php` n'ont donc pas ces middlewares, comme celles d'une API.
:::

## Le serveur

Créez le serveur :

```bash
php artisan make:mcp-server BoutiqueServer
```

La commande crée `app/Mcp/Servers/BoutiqueServer.php`. Donnez un nom, une version et des instructions au serveur. C'est ce qu'il répond à `initialize`. L'agent transmet ensuite les instructions au modèle.

```php
<?php

namespace App\Mcp\Servers;

use App\Mcp\Tools\ListerProduits;
use Laravel\Mcp\Server;
use Laravel\Mcp\Server\Attributes\Instructions;
use Laravel\Mcp\Server\Attributes\Name;
use Laravel\Mcp\Server\Attributes\Version;

#[Name('Boutique BTS')]
#[Version('1.0.0')]
#[Instructions('Catalogue de la Boutique BTS. Les prix sont en centimes : 1290 vaut 12,90 €.')]
class BoutiqueServer extends Server
{
    protected array $tools = [
        ListerProduits::class,
    ];

    protected array $resources = [
        //
    ];

    protected array $prompts = [
        //
    ];
}
```

Le serveur déclare trois listes : les outils (des actions que l'agent peut appeler), les ressources (des données qu'il peut lire, comme des fichiers) et les prompts (des modèles de demandes). Dans ce TP, nous n'utilisons que les **outils**. La classe `ListerProduits` n'existe pas encore, nous la créons juste après.

## Le premier outil : lister les produits

```bash
php artisan make:mcp-tool ListerProduits
```

Remplacez le contenu de `app/Mcp/Tools/ListerProduits.php` :

```php
<?php

namespace App\Mcp\Tools;

use App\Models\Produit;
use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\Tool;
use Laravel\Mcp\Server\Tools\Annotations\IsReadOnly;

#[Description('Liste les produits du catalogue, avec leur prix en centimes et leur stock. Peut filtrer sur une partie du nom.')]
#[IsReadOnly]
class ListerProduits extends Tool
{
    public function handle(Request $request): Response
    {
        $recherche = $request->get('recherche', '');

        $produits = Produit::query()
            ->when($recherche !== '', fn ($query) => $query->where('nom', 'like', "%{$recherche}%"))
            ->orderBy('nom')
            ->get(['id', 'nom', 'categorie', 'prix', 'stock']);

        return Response::json($produits);
    }

    public function schema(JsonSchema $schema): array
    {
        return [
            'recherche' => $schema->string()->description('Une partie du nom du produit, par exemple « usb ».'),
        ];
    }
}
```

Un outil a trois parties :

- sa description (`#[Description]`). C'est elle que lit le modèle pour décider s'il doit appeler l'outil. Elle doit dire ce que fait l'outil et ce qu'il renvoie, ici que le prix est en centimes ;
- ses paramètres (`schema()`), avec leur type et leur description. Ils sont traduits en JSON Schema. Ici il n'y en a qu'un, et il est facultatif ;
- son traitement (`handle()`). C'est du Laravel ordinaire : on lit les arguments sur `$request`, on interroge Eloquent, puis on renvoie une `Response` (`Response::json()`, `Response::text()` ou `Response::error()`).

L'attribut `#[IsReadOnly]` annonce aux clients que l'outil ne modifie rien. Attention, ce n'est qu'une indication pour l'agent : rien n'empêcherait `handle()` de modifier la base.

Le nom de l'outil vient du nom de la classe : `ListerProduits` devient `lister-produits`.

### Déclarer la route

Dans `routes/ai.php` :

```php
<?php

use App\Mcp\Servers\BoutiqueServer;
use Laravel\Mcp\Facades\Mcp;

Mcp::web('/mcp', BoutiqueServer::class);
```

Vérifiez :

```bash
php artisan route:list --path=mcp
```

```
  GET|HEAD  mcp ...... vendor/laravel/mcp/src/Server/Registrar.php:46
  DELETE    mcp ...... vendor/laravel/mcp/src/Server/Registrar.php:49
  POST      mcp ...... vendor/laravel/mcp/src/Server/Registrar.php:52
```

Seule la route `POST` nous sert, c'est par elle qu'arrivent les messages JSON-RPC. `GET` et `DELETE` répondent 405, comme le prévoit le protocole pour un serveur qui n'envoie pas de flux.

### Tester avec curl

Vérifiez que le serveur tourne (`php artisan serve`), puis interrogez-le à la main comme dans le TP précédent. Commencez par `tools/list`. L'en-tête `Accept` annonce que vous attendez du JSON. La spécification MCP l'impose à tous les clients, et OpenCode l'envoie de lui-même.

```bash
curl -s http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | jq
```

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": [
      {
        "name": "lister-produits",
        "title": "Lister Produits",
        "description": "Liste les produits du catalogue, avec leur prix en centimes et leur stock. Peut filtrer sur une partie du nom.",
        "inputSchema": {
          "properties": {
            "recherche": {
              "description": "Une partie du nom du produit, par exemple « usb ».",
              "type": "string"
            }
          },
          "type": "object"
        },
        "annotations": {
          "title": "Lister Produits",
          "readOnlyHint": true
        }
      }
    ]
  }
}
```

Retrouvez dans cette réponse la description, le paramètre et l'annotation de votre classe. Appelez ensuite l'outil :

```bash
curl -s http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"lister-produits","arguments":{"recherche":"usb"}}}' | jq
```

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "[{\"id\":9,\"nom\":\"Casque audio USB\",\"categorie\":\"Périphérique\",\"prix\":2990,\"stock\":0},{\"id\":1,\"nom\":\"Clé USB 64 Go\",\"categorie\":\"Stockage\",\"prix\":1290,\"stock\":42}]"
      }
    ],
    "isError": false
  }
}
```

`Response::json()` a transformé la collection Eloquent en texte JSON. C'est ce texte que le modèle lira.

::: tip L'inspecteur MCP
`laravel/mcp` fournit aussi une interface web pour explorer un serveur sans `curl` : `php artisan mcp:inspector mcp` (il faut Node.js, la commande télécharge l'inspecteur officiel de MCP).
:::

### Brancher OpenCode

Dans le dossier du projet :

```bash
opencode mcp add boutique --url http://localhost:8000/mcp
opencode mcp list
```

```
✓ boutique   connected
```

La commande a écrit un `opencode.json` à la racine du projet. Il ne contient aucun secret pour l'instant, vous pouvez le commiter. Lancez OpenCode et demandez :

> Quels produits de la boutique sont en rupture de stock ?

À la préparation du TP (OpenCode 2.5.1, modèle `opencode/deepseek-v4.1-flash-free`), l'agent a appelé `lister-produits` sans argument, puis a répondu que deux produits étaient en rupture : la carte microSD 128 Go à 15,90 € et le casque audio USB à 29,90 €.

Votre outil ne sait pas filtrer sur le stock. L'agent a donc tout listé, puis il a fait le tri lui-même. Il a aussi converti les centimes en euros, grâce à la description de l'outil et aux instructions du serveur.

Question :

- Effacez le mot « centimes » de la description de l'outil et des instructions du serveur, puis reposez la question. Que se passe-t-il pour les prix ?

::: details Réponse
Selon le modèle, il peut annoncer un casque à 2 990 €. Rien dans les données ne dit que `2990` est un nombre de centimes, c'est la description qui le disait. Le modèle ne voit pas votre code : il ne connaît votre outil que par sa description. Remettez-la, et commitez.
:::

::: tip Point de contrôle
`opencode mcp list` affiche `✓ boutique   connected`, et l'agent répond correctement à une question sur le catalogue. Commitez (`git add . && git commit -m "Serveur MCP : lister les produits"`).
:::

## Un deuxième outil : la fiche d'un produit

C'est à vous de jouer ! Ajoutez un outil `VoirProduit` qui renvoie la fiche complète d'un produit (description comprise) à partir de son identifiant :

- le paramètre `id` est un entier **obligatoire** (`->required()` dans le schéma) ;
- si aucun produit n'a cet identifiant, l'outil renvoie une erreur lisible : `Aucun produit avec l'identifiant 99.` ;
- l'outil ne modifie rien.

N'oubliez pas de le déclarer dans `BoutiqueServer`. Pour vérifier les arguments reçus, utilisez `$request->validate()`, comme dans un contrôleur. Il renvoie les données validées. Si la validation échoue, l'agent reçoit l'erreur et vous n'avez aucune exception à gérer.

::: details Voir l'une des solutions possibles
```php
<?php

namespace App\Mcp\Tools;

use App\Models\Produit;
use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\Tool;
use Laravel\Mcp\Server\Tools\Annotations\IsReadOnly;

#[Description('Donne la fiche complète d\'un produit (description comprise) à partir de son identifiant.')]
#[IsReadOnly]
class VoirProduit extends Tool
{
    public function handle(Request $request): Response
    {
        $donnees = $request->validate([
            'id' => 'required|integer',
        ]);

        $produit = Produit::find($donnees['id']);

        if ($produit === null) {
            return Response::error("Aucun produit avec l'identifiant {$donnees['id']}.");
        }

        return Response::json($produit);
    }

    public function schema(JsonSchema $schema): array
    {
        return [
            'id' => $schema->integer()->description('L\'identifiant du produit, donné par lister-produits.')->required(),
        ];
    }
}
```
:::

Testez les trois cas avec `curl` (un produit qui existe, `"id":99`, et aucun argument). Les deux derniers renvoient `"isError": true` :

```json
{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"Aucun produit avec l'identifiant 99."}],"isError":true}}
{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"The id field is required."}],"isError":true}}
```

Question :

- Pourquoi renvoyer `Response::error()` plutôt que lever une exception (`abort(404)` par exemple) ?

::: details Réponse
Une erreur d'outil (`isError: true`) est un résultat comme un autre. Le modèle la lit et peut se corriger, par exemple en cherchant le bon identifiant avec `lister-produits` avant de réessayer. Une exception, elle, casse l'appel. L'agent reçoit une erreur technique du protocole, sans explication utile, et le modèle ne sait pas quoi en faire.
:::

## Un outil qui écrit : modifier le stock

Le gérant aimerait demander à l'agent « le casque est de retour, passe son stock à 10 ». Créez pour cela l'outil `ModifierStock` :

```php
<?php

namespace App\Mcp\Tools;

use App\Models\Produit;
use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\Tool;
use Laravel\Mcp\Server\Tools\Annotations\IsIdempotent;

#[Description('Change la quantité en stock d\'un produit. Le nouveau stock remplace l\'ancien.')]
#[IsIdempotent]
class ModifierStock extends Tool
{
    public function handle(Request $request): Response
    {
        $donnees = $request->validate([
            'id' => 'required|integer|exists:produits,id',
            'stock' => 'required|integer|min:0|max:10000',
        ], [
            'id.exists' => 'Aucun produit avec cet identifiant.',
            'stock.min' => 'Le stock ne peut pas être négatif.',
        ]);

        $produit = Produit::find($donnees['id']);
        $ancien = $produit->stock;
        $produit->update(['stock' => $donnees['stock']]);

        return Response::text("Stock de « {$produit->nom} » : {$ancien} → {$produit->stock}.");
    }

    public function schema(JsonSchema $schema): array
    {
        return [
            'id' => $schema->integer()->description('L\'identifiant du produit.')->required(),
            'stock' => $schema->integer()->description('La nouvelle quantité en stock (0 ou plus).')->required(),
        ];
    }
}
```

Déclarez-le dans le serveur, puis testez un stock négatif et un stock correct :

```
{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"Le stock ne peut pas être négatif."}],"isError":true}}
{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"Stock de « Carte microSD 128 Go » : 0 → 25."}],"isError":false}}
```

Questions :

- Pourquoi `#[IsIdempotent]` plutôt que `#[IsReadOnly]` ? Qu'est-ce que cette annotation promet ?
- Le modèle aurait pu envoyer `"stock": "dix"` ou `-4`. Qui l'en empêche : le schéma, ou la validation ?
- Qui, sur le réseau, peut maintenant changer le stock de votre boutique ?

::: details Réponse
- L'outil modifie la base, il n'est donc pas en lecture seule. En revanche, l'appeler deux fois avec les mêmes arguments donne le même résultat : le stock vaut 10, pas 20. C'est ce que promet `#[IsIdempotent]`. Un agent peut donc réessayer sans risque après une erreur réseau.
- La validation. Le schéma décrit ce que l'outil attend, pour aider le modèle, mais `laravel/mcp` ne le fait pas respecter. C'est `$request->validate()` qui protège la base. Les arguments d'un agent se vérifient comme ceux d'un formulaire.
- N'importe qui. Le `curl` ci-dessus n'avait aucun jeton, donc toute personne qui peut joindre votre serveur peut appeler `modifier-stock`. Pour un outil de lecture sur un catalogue public, ce n'est pas très grave. Pour un outil qui écrit, ce n'est pas acceptable.
:::

## Protéger le serveur avec Sanctum

Le serveur va exiger un jeton, comme sio-bdd. Laravel sait déjà en fabriquer, avec les jetons d'API de **Sanctum**.

### Installer Sanctum

```bash
php artisan install:api
```

La commande installe Sanctum et crée la table `personal_access_tokens` (elle propose de lancer la migration : acceptez). Elle crée aussi un fichier `routes/api.php` dont nous ne nous servirons pas.

Comme l'indique la commande, ajoutez le trait `HasApiTokens` au modèle `User` :

```php
use Laravel\Sanctum\HasApiTokens;

class User extends Authenticatable
{
    use HasApiTokens, HasFactory, Notifiable;
    // …
}
```

Puis protégez la route du serveur MCP, dans `routes/ai.php` :

```php
Mcp::web('/mcp', BoutiqueServer::class)->middleware('auth:sanctum');
```

Recommencez un `curl` sans jeton :

```
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer realm="mcp", error="invalid_token"

{"message":"Unauthenticated."}
```

::: warning Une erreur 500 au lieu de la 401 ?
Vérifiez que votre `curl` envoie bien l'en-tête `Accept: application/json, text/event-stream`. Sans lui, Laravel croit parler à un navigateur. Il ne répond pas 401, il essaie de le rediriger vers la page de connexion, et cette page n'existe pas dans ce projet (`Route [login] not defined` dans `storage/logs/laravel.log`). Un client MCP envoie toujours cet en-tête, il n'a donc pas ce problème.
:::

### Créer un jeton

Le gérant a besoin d'un jeton pour son agent. Créez-le avec Tinker :

```bash
php artisan tinker --execute 'echo App\Models\User::where("email", "gerant@bts.local")->first()->createToken("opencode")->plainTextToken;'
```

```
1|Zx8w…
```

Comme sur sio-bdd, le jeton en clair n'est affiché qu'une fois : la table `personal_access_tokens` n'en garde qu'une empreinte. Le `1|` du début est l'identifiant du jeton dans la table.

### Savoir qui appelle

Avec `auth:sanctum`, `$request->user()` renvoie l'utilisateur à qui appartient le jeton. Ajoutez son nom au message de `ModifierStock`, pour que l'on sache qui a changé le stock :

```php
        // L'utilisateur du jeton Sanctum (auth:sanctum dans routes/ai.php)
        $auteur = $request->user()->name;

        return Response::text("Stock de « {$produit->nom} » : {$ancien} → {$produit->stock} (par {$auteur}).");
```

Avec le jeton :

```bash
curl -s http://localhost:8000/mcp \
  -H "Authorization: Bearer $BOUTIQUE_MCP_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"modifier-stock","arguments":{"id":9,"stock":4}}}'
```

```
{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"Stock de « Casque audio USB » : 0 → 4 (par Gérant BTS)."}],"isError":false}}
```

### Donner le jeton à OpenCode

L'`opencode.json` du projet est commité, le jeton ne doit donc pas y être écrit. Mettez-le dans une variable d'environnement (dans votre `~/.bashrc`), et faites-y référence :

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "boutique": {
        "type": "remote",
        "url": "http://localhost:8000/mcp",
        "oauth": false,
        "headers": {
          "Authorization": "Bearer {env:BOUTIQUE_MCP_TOKEN}"
        }
      }
    }
  }
}
```

`{env:BOUTIQUE_MCP_TOKEN}` est remplacé par la variable au démarrage, et `"oauth": false` indique que l'authentification passe par l'en-tête. Attention au piège vu dans [le TP précédent](./mcp.md#ajouter-le-serveur) : après avoir ajouté la variable, relancez le service d'OpenCode (`opencode service restart`), puis vérifiez avec `opencode mcp list`.

::: tip Point de contrôle
Sans jeton, `curl` reçoit une 401. Avec le jeton, OpenCode est connecté (`✓ boutique   connected`) et `modifier-stock` indique « (par Gérant BTS) ». `git status` ne montre aucun jeton dans les fichiers du projet. Commitez.
:::

## Garder la main : les permissions

Le serveur sait maintenant qui l'appelle, mais l'agent peut encore modifier le stock sans vous demander. Pour qu'il demande d'abord, ajoutez une règle à l'`opencode.json` du projet :

```json
{
  "permissions": [
    { "action": "boutique_modifier-stock", "resource": "*", "effect": "ask" }
  ]
}
```

Demandez à l'agent « Le casque audio USB est de retour : passe son stock à 10. ». Il retrouve l'identifiant du casque avec `lister-produits`, sans rien demander puisque c'est une lecture. Il s'arrête ensuite avant `modifier-stock`. OpenCode vous montre l'appel prévu, avec ses arguments, et attend votre réponse.

![Une session OpenCode : la demande « Le casque audio USB est de retour : passe son stock à 10. », puis « 2 thoughts, 2 tools » et l'appel en attente boutique.modifier-stock [id=9, stock=10]. En bas, l'encadré « Permission required, Call tool boutique_modifier-stock » avec trois choix : Allow once (sélectionné), Always allow et Reject](./res/mcp_laravel_permission.png)

Questions :

- Vous avez maintenant deux protections : `auth:sanctum` sur le serveur, et la règle `ask` dans OpenCode. Laquelle protège la boutique d'une autre personne du réseau ? Laquelle vous protège d'une erreur de votre agent ?
- L'agent est lancé en mode non interactif (`opencode run "…"`). Que devient la demande d'autorisation ?

::: details Réponse
- C'est `auth:sanctum`, côté serveur, qui protège la boutique d'une autre personne. La règle `ask` n'existe que dans votre OpenCode, un `curl` ne la connaît pas. Contre une erreur de votre agent, c'est la règle `ask` : l'agent a un jeton valide, le serveur le laisse donc passer. Il faut les deux.
- Personne ne peut répondre, l'appel est refusé d'office : `permission requested: boutique_modifier-stock (*); auto-rejecting`. L'agent répond qu'il n'a pas pu modifier le stock, et la base ne change pas.
:::

## Tester le serveur avec PHPUnit

`laravel/mcp` permet d'appeler un outil directement depuis un test, sans serveur HTTP et sans agent, avec `BoutiqueServer::tool(ListerProduits::class, [...])`. `actingAs()` fournit l'utilisateur, comme le ferait le jeton.

Créez `tests/Feature/BoutiqueServerTest.php` :

```php
<?php

namespace Tests\Feature;

use App\Mcp\Servers\BoutiqueServer;
use App\Mcp\Tools\ListerProduits;
use App\Mcp\Tools\ModifierStock;
use App\Mcp\Tools\VoirProduit;
use App\Models\Produit;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class BoutiqueServerTest extends TestCase
{
    use RefreshDatabase;

    public function test_lister_produits_filtre_sur_le_nom(): void
    {
        Produit::factory()->create(['nom' => 'Clé USB 64 Go']);
        Produit::factory()->create(['nom' => 'Switch 8 ports']);

        BoutiqueServer::tool(ListerProduits::class, ['recherche' => 'usb'])
            ->assertOk()
            ->assertSee('Clé USB 64 Go')
            ->assertDontSee('Switch 8 ports');
    }

    public function test_voir_produit_inconnu_renvoie_une_erreur(): void
    {
        BoutiqueServer::tool(VoirProduit::class, ['id' => 999])
            ->assertHasErrors(['Aucun produit avec l\'identifiant 999.']);
    }

    public function test_modifier_stock_met_a_jour_la_base(): void
    {
        $gerant = User::factory()->create(['name' => 'Gérant BTS']);
        $produit = Produit::factory()->create(['stock' => 0]);

        BoutiqueServer::actingAs($gerant)
            ->tool(ModifierStock::class, ['id' => $produit->id, 'stock' => 12])
            ->assertOk()
            ->assertSee('(par Gérant BTS)');

        $this->assertSame(12, $produit->fresh()->stock);
    }

    public function test_un_stock_negatif_est_refuse(): void
    {
        $produit = Produit::factory()->create(['stock' => 5]);

        BoutiqueServer::actingAs(User::factory()->create())
            ->tool(ModifierStock::class, ['id' => $produit->id, 'stock' => -1])
            ->assertHasErrors(['Le stock ne peut pas être négatif.']);

        $this->assertSame(5, $produit->fresh()->stock);
    }

    public function test_le_serveur_refuse_un_appel_sans_jeton(): void
    {
        $this->postJson('/mcp', ['jsonrpc' => '2.0', 'id' => 1, 'method' => 'tools/list'])
            ->assertUnauthorized();
    }
}
```

```bash
php artisan test --filter=BoutiqueServerTest
```

```
   PASS  Tests\Feature\BoutiqueServerTest
  ✓ lister produits filtre sur le nom
  ✓ voir produit inconnu renvoie une erreur
  ✓ modifier stock met a jour la base
  ✓ un stock negatif est refuse
  ✓ le serveur refuse un appel sans jeton

  Tests:    5 passed (10 assertions)
```

Le dernier test passe par HTTP, donc par le middleware. Il vérifie que la protection est bien en place : si quelqu'un retire un jour `->middleware('auth:sanctum')`, il échouera.

Question :

- Les deux tests sur `ModifierStock` vérifient aussi la base (`$produit->fresh()->stock`), et pas seulement le message renvoyé. Pourquoi ?

::: details Réponse
Parce que le message peut être faux. Un outil peut annoncer « Stock : 0 → 12 » sans avoir rien enregistré, à cause d'un `update()` oublié ou d'un attribut absent de `$fillable`. Pour le stock négatif, il faut vérifier que la base n'a pas changé, le texte de l'erreur ne le prouve pas. Vous avez déjà vu ce problème avec les [tests trop complaisants](./limites.md#des-tests-trop-complaisants).
:::

::: tip Point de contrôle
`php artisan test` : tous les tests passent, ceux du projet de départ compris. Commitez.
:::

## À vous de jouer

Le gérant veut pouvoir ajouter un produit au catalogue depuis son agent. Écrivez l'outil `AjouterProduit` :

- les paramètres `nom`, `categorie`, `description` et `prix` sont obligatoires, `stock` est facultatif (0 par défaut) ;
- la catégorie est l'une des quatre du catalogue : Stockage, Réseau, Périphérique, Carte (pensez à `->enum([...])` dans le schéma, et à la règle `in:` dans la validation) ;
- le prix est un nombre entier de centimes : un prix envoyé en euros (`22.9`) est refusé avec un message qui explique l'unité attendue ;
- deux produits ne peuvent pas porter le même nom ;
- l'outil répond avec le numéro du produit créé et son prix formaté.

Écrivez aussi deux tests : un ajout réussi (vérifiez la base avec `assertDatabaseHas`), et un prix en euros refusé (vérifiez que rien n'a été créé avec `assertDatabaseMissing`). Enfin, réglez la permission d'OpenCode pour cet outil, et justifiez votre choix (`allow`, `ask` ou `deny`) dans le message de commit.

::: details Voir l'une des solutions possibles
```php
<?php

namespace App\Mcp\Tools;

use App\Models\Produit;
use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\Tool;

#[Description('Ajoute un produit au catalogue. Le prix est en centimes : 1290 pour 12,90 €.')]
class AjouterProduit extends Tool
{
    public function handle(Request $request): Response
    {
        $donnees = $request->validate([
            'nom' => 'required|string|max:255|unique:produits,nom',
            'categorie' => 'required|in:Stockage,Réseau,Périphérique,Carte',
            'description' => 'required|string|max:500',
            'prix' => 'required|integer|min:1',
            'stock' => 'integer|min:0',
        ], [
            'nom.unique' => 'Un produit porte déjà ce nom.',
            'categorie.in' => 'Catégorie inconnue : Stockage, Réseau, Périphérique ou Carte.',
            'prix.integer' => 'Le prix doit être un nombre entier de centimes (1290 pour 12,90 €).',
        ]);

        $produit = Produit::create($donnees);

        return Response::text("Produit n°{$produit->id} « {$produit->nom} » ajouté à {$produit->prixFormate()}.");
    }

    public function schema(JsonSchema $schema): array
    {
        return [
            'nom' => $schema->string()->description('Le nom du produit.')->required(),
            'categorie' => $schema->string()->enum(['Stockage', 'Réseau', 'Périphérique', 'Carte'])->required(),
            'description' => $schema->string()->description('Une phrase de présentation.')->required(),
            'prix' => $schema->integer()->description('Le prix en centimes : 1290 pour 12,90 €.')->required(),
            'stock' => $schema->integer()->description('La quantité en stock (0 par défaut).'),
        ];
    }
}
```

Les tests :

```php
    public function test_ajouter_produit_cree_le_produit(): void
    {
        BoutiqueServer::actingAs(User::factory()->create())
            ->tool(AjouterProduit::class, [
                'nom' => 'Hub USB-C',
                'categorie' => 'Périphérique',
                'description' => 'Quatre ports USB 3.',
                'prix' => 2290,
            ])
            ->assertOk()
            ->assertSee('22,90 €');

        $this->assertDatabaseHas('produits', ['nom' => 'Hub USB-C', 'prix' => 2290, 'stock' => 0]);
    }

    public function test_un_prix_en_euros_est_refuse(): void
    {
        BoutiqueServer::actingAs(User::factory()->create())
            ->tool(AjouterProduit::class, [
                'nom' => 'Hub USB-C',
                'categorie' => 'Périphérique',
                'description' => 'Quatre ports USB 3.',
                'prix' => 22.9,
            ])
            ->assertHasErrors(['Le prix doit être un nombre entier de centimes (1290 pour 12,90 €).']);

        $this->assertDatabaseMissing('produits', ['nom' => 'Hub USB-C']);
    }
```

Pour la permission, `ask` est un bon choix. Un ajout se rattrape, puisqu'on peut supprimer le produit. Mais il est visible par les clients du site, et vous voulez relire le nom, la catégorie et le prix avant.
:::

Le challenge, pour ceux qui ont fini : un outil `SupprimerProduit`. Annoncez-le comme destructif avec `#[IsDestructive]` (de `Laravel\Mcp\Server\Tools\Annotations`), vérifiez l'annotation `destructiveHint` dans `tools/list`, testez-le, et choisissez sa permission dans OpenCode. Dernière question : cet outil devait-il vraiment exister ? Le gérant a-t-il besoin de supprimer un produit, ou de le retirer de la vente ?

## Conclusion

Dans ce TP, vous avez :

- ajouté un serveur MCP à un projet Laravel existant, avec `laravel/mcp`, sans toucher au site ;
- écrit des outils avec une description, des paramètres et un traitement, et vu que le modèle ne connaît vos outils qu'à travers leur description ;
- validé les arguments envoyés par l'agent, et renvoyé des erreurs qu'il peut comprendre ;
- testé le serveur avec `curl`, OpenCode et PHPUnit ;
- protégé le serveur avec un jeton Sanctum, et limité ce que votre agent peut faire sans vous demander.

Vous avez maintenant utilisé un serveur MCP, et vous en avez écrit un. Avant de brancher un serveur trouvé ailleurs, lisez la liste de ses outils et réglez leurs permissions.

Pensez à pousser votre dépôt.

👋 Si vous avez des questions, n'hésitez pas.
