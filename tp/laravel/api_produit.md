---
description: Nous avons vu la puissance de Laravel dans les précédents TP. Nous allons voir que nous pouvons également créer des API avec Laravel.
---

# Des API avec Laravel

Dans ce TP nous allons voir comment il est possible de créer des API avec Laravel. En reprenant les bases vues dans les TP précédents, nous allons voir comment il est possible de créer une API permettant de gérer des données.

::: details Sommaire
[[toc]]
:::

::: tip Un instant

Avant de continuer, dans ce TP, nous allons réaliser des API. Les API en elles-mêmes ne servent pas directement. Elles seront utilisées par des applications mobiles ou des sites web.

Nous allons donc voir comment créer des API et comment les utiliser.

Vous utiliserez les outils que vous souhaitez pour tester les API. Je vous conseille d'utiliser [Postman](https://www.postman.com/) qui est un outil très pratique pour tester les API.

Plus tard, dans le cours de développement Flutter vous utiliserez ces API pour générer une application dynamique.

:::

## Les slides

Avant de commencer, voici une présentation rapide de la partie théorie de notre TP du jour : ce qu'est une API, pourquoi le JSON, les verbes REST et la question de la protection.

<ClientOnly>
<SlidesDeck src="laravel_api" />
</ClientOnly>

## Description du projet

Ici, pas de HTML ni de CSS. Nous allons uniquement manipuler de la donnée et la renvoyer au format JSON. Notre projet va permettre :

- Lister les produits présents en base de données.
- Commander un ou plusieurs produits.
- Se connecter avec un compte client.

::: tip API, JSON ?
Une API est le cœur de beaucoup de systèmes moderne. Il est important de comprendre ce concept dès à présent. Pourquoi faire une API ?

Une API va nous permettre de séparer la logique entre client et serveur afin de réaliser si vous le souhaitez différent client pour la même donnée (exemple Twitter avec des clients multiplates-formes).

Pourquoi préférer une API « JSON / XML » à un retour HTML basic ? Tout simplement, car l'API va être universelle; nous pourrons donc l'utiliser dans un site Internet, mais également dans une application ou n'importe quel client applicatif (web, Android, iOs, une voiture, une TV…).
:::

![Une API, plusieurs clients](./ressources/api_architecture.svg)

Pour que cette API serve à quelque chose, nous allons aussi écrire un client : une petite boutique en VueJS, dans un dossier à part, à côté du projet Laravel. Une page par fonctionnalité : la liste, le détail d'un produit, l'ajout, les commandes. Nous la compléterons à chaque nouvelle route. Voici ce que donne la liste des produits une fois terminée :

![La boutique VueJS, la liste des produits](./ressources/api_vue_liste.png)

## Prérequis

Pour pouvoir réaliser ce TP, vous devez avoir installé Composer sur votre machine. Je vous invite à suivre la documentation officielle : [https://getcomposer.org/download/](https://getcomposer.org/download/) si ce n'est pas déjà fait.

Pour la boutique, vous devez avoir fait le TP [Pratiquer l'Ajax](/tp/javascript/tp4.md) (`fetch` et JSON). Aucune connaissance de VueJS n'est nécessaire, nous le découvrirons pas à pas.

## Mise en place du projet

Avant d'écrire la moindre route, il nous faut un projet Laravel branché sur la base de données, avec des données de test dedans.

### La base de données

Dans ce TP, nous allons inverser la manière dont nous utilisons laravel. Habituellement, nous créons une base de données et nous créons ensuite les migrations. Ici je vais vous fournir un script SQL qui va créer la base de données et les tables.

```sql

CREATE TABLE clients (
  id int(11) NOT NULL PRIMARY KEY AUTO_INCREMENT,
  nom varchar(255) COLLATE utf8_bin NOT NULL,
  prenom varchar(255) COLLATE utf8_bin NOT NULL,
  email varchar(255) COLLATE utf8_bin NOT NULL,
  password varchar(255) COLLATE utf8_bin NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8 COLLATE=utf8_bin;

CREATE TABLE commandes (
  id int(11) NOT NULL PRIMARY KEY AUTO_INCREMENT,
  id_client int(11) NOT NULL,
  id_produit int(11) NOT NULL,
  quantite int(11) NOT NULL,
  date date NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8 COLLATE=utf8_bin;

CREATE TABLE produits (
  id int(11) NOT NULL PRIMARY KEY AUTO_INCREMENT,
  nom varchar(255) COLLATE utf8_bin NOT NULL,
  description varchar(255) COLLATE utf8_bin NOT NULL,
  lien_image varchar(255) COLLATE utf8_bin NOT NULL,
  prix decimal(10,2) NOT NULL,
  tva decimal(10,2) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8 COLLATE=utf8_bin;

ALTER TABLE commandes
  ADD KEY fk_idClient (id_client),
  ADD KEY fk_idProduit (id_produit),
  ADD CONSTRAINT fk_idClient FOREIGN KEY (id_client) REFERENCES `clients` (id) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT fk_idProduit FOREIGN KEY (id_produit) REFERENCES produits (id) ON DELETE CASCADE ON UPDATE CASCADE;
```

::: tip C'est à vous

Je vous laisse créer la base de données en utilisant le script SQL ci-dessus. Vous pouvez utiliser le logiciel de votre choix pour créer la base de données.

:::

### Création du projet

Maintenant que nous avons notre base de données, nous allons créer notre projet. Pour cela, nous allons utiliser la commande `create-project` de Composer.

Ce TP se termine avec deux projets : l'API (Laravel) et son client, la boutique VueJS. Les deux vivent dans un même dossier, `ma-boutique/`, avec des noms simples, `api` et `client` :

```
ma-boutique/
├── api/      → le projet Laravel, créé maintenant
└── client/   → la boutique VueJS, créée plus tard dans le TP
```

```bash
mkdir ma-boutique
cd ma-boutique
composer create-project --prefer-dist laravel/laravel api
```

La commande va télécharger l'ensemble des dépendances nécessaires et va créer un dossier `api/` avec les sources. C'est dans ce dossier que se passe toute la partie Laravel du TP : pensez à vous y placer (`cd api`) avant chaque commande `php artisan` ou `composer`.

::: details vous avez récupéré le projet via GIT ?

Si vous avez récupéré le projet depuis GIT vous n'allez bien évidemment pas utiliser la commande `create-project`… Par contre vous allez devoir réinstaller les dépendances (`vendor`) de votre projet. C'est très simple :

Dans le dossier de votre projet, lancer la commande :

```sh
composer install
```

:::

### Initialisation

Votre nouveau projet contient un fichier `.env` ouvrez-le, et indiquer à Laravel la base de données à utiliser.

### Tester le projet

Avant de commencer à coder, nous allons tester que notre projet fonctionne correctement. Pour cela, nous allons utiliser la commande `serve` de Laravel.

```bash
php artisan serve
```

### Activer les API

Depuis Laravel 11, la partie API n'est plus activée par défaut. Pour activer la partie API, il suffit de réaliser la commande suivante :

```sh
php artisan install:api
```

### Importer la base de données

L'idée de ce TP est de générer automatiquement les modèles à partir de la structure de votre base de données.

Pourquoi générer nos modèles ? L'avantage de générer nos modèles c'est qu'ils vont vraiment être complets.

Ils contiendront évidemment les, `$fillable` mais également les jointures entre les tables !

#### Installer le générateur de modèle

Pour générer les modèles, nous allons utiliser un plugin que nous allons ajouter avec Composer.

Le plugin en question [Reliese Laravel Model Generator](https://github.com/reliese/laravel)

Pour l'installer, la procédure est simple :

```sh
composer require reliese/laravel --dev
php artisan vendor:publish --tag=reliese-models
php artisan config:clear
```

::: tip Un instant !

Qu'avez-vous installé ? Quels fichiers ont été modifiés ? Je vous laisse regarder, nous allons en parler !

:::

#### Générer les modèles

::: danger Attention

Avant de générer les modèles, je vous laisse vérifier la configuration de votre, `.env` notamment au niveau de la base de données.

:::

Maintenant que votre base de données est configurée et prête à être utilisée depuis Laravel, nous allons pouvoir générer l'ensemble des modèles de notre application.

Pour générer **l'ensemble des modèles,** nous allons saisir une nouvelle commande (celle-ci a été ajoutée par le plugin que vous venez d'ajouter) :

```sh
php artisan code:models
```

::: tip C'est rapide et ça fonctionne !
En quelques secondes le plugin a créé l'ensemble des modèles de votre projet. Je vous laisse regarder les modifications dans votre projet, et surtout le dossier `models`
:::

#### Les modèles générés

Avant d'aller plus loin, regardons ensemble un peu les modèles :

![Les modèles](./ressources/api_project_modele.jpg)

Vous vous souvenez des jointures ? Je vous avais expliqué qu'il était possible de les définir dans Laravel pour requêter simplement votre base de données. Dans le code généré par le plugin, nous avons évidemment celle-ci, voilà un exemple :

![Les modèles](./ressources/api_project_modele_jointure.jpg)

::: danger STOP

Ici, pas de magie ! Le plugin ne fait qu'écrire du code à votre place. Le code vous ne pouvez **évidemment pas l'inventer,** il est dans la documentation officielle de Laravel.

Vous l'avez oublié ? Pas de problème :

[Aide mémoire Laravel](/cheatsheets/laravel/quick.html)
[La documentation de base](https://laravel.com/docs/8.x/eloquent)
[Les jointures et Eloquent](https://laravel.com/docs/8.x/eloquent-relationships)

:::

### Créer un jeu de données de test

Nous avons donc maintenant une base de données de test. Avant d'aller plus loin… Je vous laisse insérer des données fictives pour que nous ayons un peu de contenu.

Vous avez deux façons de faire ça :

- Directement en base « manuellement ».
- [Via Une Factories + Un Seeder de Laravel](https://laravel.com/docs/8.x/seeding)

L'avantage du seeder ? Il va permettre de créer beaucoup de données en un rien de temps ! 50 Clients ? Aucun problème !

#### Autoriser les factories

Pour permettre à votre Modèle d'être « rempli », vous devez vérifier que la classe possède bien les use suivants (à mettre dans la classe du modèle) :

```php
use HasApiTokens, HasFactory, Notifiable;
```

::: details Exemple

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Notifications\Notifiable;
use Laravel\Sanctum\HasApiTokens;

class Client extends Model
{
    use HasApiTokens, HasFactory, Notifiable;

    // ... le reste du code
}
```

::: danger Attention aux imports

N'oublier pas d'importer les classes nécessaires pour utiliser les factories.

```php
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Notifications\Notifiable;
use Laravel\Sanctum\HasApiTokens;
```

:::

⚠️ Sans cela, vous ne pourrez pas utiliser les factories. Le générateur ne les ajoute pas : pensez-y aussi pour le modèle `Produit`.

#### Créer une factory

```shell
php artisan make:factory ClientFactory
```

Je vous laisse configurer la factory (`/database/factories/ClientFactory.php`) en prenant exemple sur celle de la partie User. Mais dans les grandes lignes, il faut ajouter.

```php
public function definition(){
  return [
      'nom' => $this->faker->firstName,
      'prenom' => $this->faker->lastName,
      'email' => fake()->unique()->safeEmail(),
      'password' => password_hash($this->faker->password, PASSWORD_DEFAULT),
  ];
}
```

La factory permet de générer un tableau associatif qui sera utilisé par le seeder pour créer les données.

La liste des options disponible pour fake est [disponible ici](https://github.com/fzaninotto/Faker)

#### Définir votre Seeder

Éditer maintenant le DatabaseSeeder pour ajouter dans le run() :

```php
Client::factory()->count(50)->create();
```

```shell
php artisan db:seed
# Vous avez maintenant 50 clients dans votre table
```

#### Et les Produits ?

C'est à vous que je vous laisse réaliser la même opération pour les produits.

::: tip Aide
pour l'image du produit, vous pouvez utiliser [https://picsum.photos/200/300](https://picsum.photos/200/300) pour générer des images aléatoires.
:::

## Première route : la liste des produits

La création d'une API va être très proche de ce que nous connaissons déjà. Première étape, créez un contrôleur ; pour rappel celui-ci permet de gérer le trafic et de répondre aux demandes des / du client.

Notre API sera très simple, elle contiendra pour commencer **4 routes / fonctionnalités** :

| Méthode | Chemin                | Fonctionnalité                                                              |
| ------- | --------------------- | --------------------------------------------------------------------------- |
| GET     | `/api/produits`       | Liste de l'ensemble des produits                                            |
| GET     | `/api/produits/{id}`  | Obtention du produit spécifié en paramètre `id`                             |
| POST    | `/api/produits`       | Ajouter un nouveau produit dans la table `produits`                         |
| POST    | `/api/commandes`      | Ajout d'une nouvelle commande pour « un produit » et « un client »          |

Une requête vers une API, c'est un verbe HTTP, un chemin, et du JSON dans les deux sens :

![Anatomie d'une requête et d'une réponse JSON](./ressources/api_requete_reponse.svg)

### Le contrôleur et sa première route

Vous avez maintenant à votre disposition l'ensemble des modèles de votre base de données.

Les modèles seuls ne sont pas très utiles. Nous allons donc déclarer un contrôleur qui va nous permettre de les requêter.

#### 1. Création du contrôleur

```sh
php artisan make:controller ProduitsController
```

#### 2. Déclarer les routes

Nous allons créer une nouvelle route qui va nous permettre d'appeler le `ProduitsController` et de récupérer l'ensemble des produits.

Vu que nous réalisons une API REST, nous allons placer cette route dans le fichier `routes/api.php`

```php
Route::get('/produits', [ProduitsController::class, "liste"]);
```

::: danger un instant ✋

En PHP objet il y a la notion de namespace, Laravel utilise de base les namespace, ça veut dire que nous allons avoir à utiliser le mot clé `use` pour importer (include). Quand vous voulez utiliser une classe qui n'est pas dans le même fichier, il faudra déclarer l'emplacement via un `use`. Exemple, pour que la classe `Demo` soit accessible depuis une autre classe, il faudra :

```php
use App\Models\Demo;
```

- ⚠️ Si vous utilisez **PHPStorm,** cet import sera automatique.
- ⚠️ Si vous utilisez **VSCode,** il faudra passer par une extension [disponible ici](https://marketplace.visualstudio.com/items?itemName=MehediDracula.php-namespace-resolver)

Pour **PHPStorm**, alt+entrée permettra de déclencher l'ajout dû use.

Pour **VSCode** je vous laisse regarder l'usage de l'extension :

![Namespace Resolver](../../cheatsheets/laravel/res/namespace_resolver.gif)

:::

#### 3. Déclarer la méthode

Si vous avez bien suivi, vous avez compris que nous allons devoir ajouter dans notre `ProduitsController` une méthode `liste`.

Dans votre contrôleur, ajouter le code suivant :

```php
    function liste(){
        return response()->json(Produit::all());
    }
```

La méthode `response()->json()` permet de retourner un objet JSON. C'est une méthode de Laravel qui permet de retourner un objet JSON.

Elle prend en paramètre un tableau associatif qui sera converti en JSON. Ici nous retournons l'ensemble des produits. Pour cela nous utilisons la méthode `all()` qui permet de récupérer l'ensemble des produits. Cette méthode est disponible sur tous les modèles.

::: tip Et oui !
C'est aussi simple que ça ! Avec cette simple méthode, vous avez écrit votre première API.

<center><iframe src="https://giphy.com/embed/UtQHZEv5M7POO8t2WW" width="280" height="160" frameBorder="0" class="giphy-embed" allowFullScreen></iframe></center>
:::

#### 4. Testons

Pour tester, il suffit de lancer votre serveur et d'aller sur la route `/api/produits`.

Pour tester, nous avons deux cas, soit vous avez un navigateur, soit vous avez un outil de requête HTTP.

**Avec un navigateur**

Si vous avez un navigateur, vous pouvez aller sur la route `/api/produits` et vous devriez voir un tableau JSON (Chrome propose une case « Pretty-print » pour le rendre lisible) :

![La liste des produits en JSON dans le navigateur](./ressources/api_produits_navigateur.png)

**Avec un outil de requête HTTP**

Nous allons pouvoir le tester, pour tester les API c’est plutôt simple. Il suffit d’utiliser des outils tels que [Postman](https://www.getpostman.com/), l’idée c’est de se construire un « cahier » de test vous permettant de valider le fonctionnement de votre application rapidement (comprendre dès que vous modifiez le code). C’est dans ce but que je vous ai préparé une collection de « tests » qui devrait vous permettre de valider rapidement le bon fonctionnement de vos API.

(Pssst! La création de comptes **n'est pas obligatoire**) <-- ⚠️⚠️

Ici nous allons utiliser un outil qui va nous permettre de faire des requêtes HTTP.

Cet outil s'appelle **Postman** et est disponible [ici](https://www.postman.com/downloads/)

Cette application va nous permettre de faire des requêtes HTTP et de voir les réponses. Elle est très pratique pour tester les API, c'est un standard en entreprise.

Nous allons le tester ensemble.

- Lancez Postman
- Créez une nouvelle requête
- Dans la barre d'adresse, tapez `http://localhost:8000/api/produits`
- Cliquez sur le bouton `Send`

Vous devriez voir une réponse de type `200` et un tableau JSON. En ligne de commande, `curl` donne le même résultat, en-têtes compris :

```
$ curl -i http://localhost:8000/api/produits
HTTP/1.1 200 OK
Content-Type: application/json

[{"id":1,"nom":"rem quos","description":"Nobis perferendis voluptatem nulla consequatur.","lien_image":"https://picsum.photos/200/300","prix":199.11,"tva":20},{"id":2,"nom":"dolores quam",…
```

## La boutique VueJS : la liste des produits

Votre première route fonctionne, mais elle ne parle pour l'instant qu'à Postman. Un client, lui, doit afficher les produits avec leur image. Nous allons donc démarrer la boutique : elle communiquera avec votre projet Laravel uniquement par l'API, et nous l'enrichirons à chaque nouvelle route.

La boutique va récupérer les produits **en Ajax** : la page se charge, puis le JavaScript demande les données à l'API avec `fetch` et les affiche. C'est ce que vous avez pratiqué dans le TP [Pratiquer l'Ajax](/tp/javascript/tp4.md), dans sa partie « Le serveur génère juste la donnée (au format JSON) ». Ici il n'y a plus du tout de Blade : la page est construite par le JavaScript, qui ne fait qu'afficher le JSON de l'API. Une application mobile s'y prendrait de la même façon.

::: details L'Ajax et les promesses, un rappel

L'Ajax, c'est charger du contenu **après** le chargement de la page, sans la recharger. C'est grâce à lui que Gmail affiche vos nouveaux mails ou qu'un chat se met à jour tout seul.

Le mot important est **asynchrone**. Jusqu'ici, quand vous écriviez une ligne de code, son résultat était disponible à la ligne suivante. Avec l'Ajax, ce n'est plus vrai : la demande part à la ligne 1, mais la réponse arrive « plus tard » (le réseau, le serveur, la base de données prennent du temps). Combien de temps ? Vous ne le savez pas.

C'est pour cela que `fetch` ne renvoie pas la réponse, mais une **promesse** (_Promise_) : « je vous donnerai la réponse quand elle sera là ». Avec `.then(...)`, vous donnez la fonction à exécuter **à ce moment-là**. Ce n'est pas vous qui l'appelez, c'est le navigateur, quand la réponse arrive.

```js
fetch("http://localhost:8000/api/produits") // 1. part tout de suite, renvoie une promesse
  .then((response) => response.json())        // 3. la réponse est là : on lit son JSON (encore une promesse)
  .then((data) => (produits.value = data));   // 4. le JSON est lu : on le range dans la page

console.log("Je m'affiche AVANT les produits"); // 2. exécuté sans attendre la réponse
```

![fetch et ses promesses](./ressources/api_vue_promesse.svg)

Le piège classique, au début : écrire du code juste après le `fetch` en pensant que les données sont déjà là. Elles ne le sont pas encore : tout ce qui a besoin de la réponse doit être **dans** un `.then`.

:::

### VueJS, pourquoi faire ?

Pour afficher les produits, nous pourrions faire comme dans le TP Ajax : construire le HTML nous-mêmes, en JavaScript.

```js
const liste = document.querySelector("#produits");
liste.innerHTML = "";
for (const produit of data) {
  liste.innerHTML += "<article><h3>" + produit.nom + "</h3></article>";
}
```

Pour une liste figée, ça fonctionne. Mais une boutique bouge tout le temps : un produit ajouté ici, une commande supprimée là, la page suivante de la liste… À chaque fois il faudrait retrouver les éléments concernés et refaire leur HTML à la main. C'est long, et fragile.

[VueJS](https://vuejs.org/) prend le problème à l'envers. Vous décrivez une seule fois à quoi ressemble la page, en fonction des données : c'est le **template**. Après cela vous ne changez plus que les données, et VueJS met la page à jour tout seul.

> Vous vous occupez des données, VueJS s'occupe de la page.

Bonne nouvelle : un template VueJS ressemble beaucoup à une vue Blade.

| VueJS (dans le navigateur)                         | Blade (sur le serveur)                                    | Rôle                                      |
| -------------------------------------------------- | --------------------------------------------------------- | ----------------------------------------- |
| <code v-pre>{{ produit.nom }}</code>               | <code v-pre>{{ $produit->nom }}</code>                    | Afficher une valeur                       |
| `v-for="produit in produits"`                      | `@foreach ($produits as $produit)`                        | Répéter un bloc                           |
| `v-if="produit"`                                   | `@if ($produit)`                                          | Afficher un bloc sous condition           |
| `:src="produit.lien_image"`                        | <code v-pre>src="{{ $produit->lien_image }}"</code>       | Calculer la valeur d'un attribut          |
| `@click="commander()"`                             | aucun                                                     | Réagir à un clic                          |
| `v-model="nouveauProduit.nom"`                     | aucun                                                     | Relier un champ de formulaire à une donnée |

Pas de panique, vous n'avez rien à apprendre par cœur : chaque syntaxe sera expliquée la première fois que nous l'utiliserons. Ce tableau vous servira d'aide-mémoire.

::: details Question : Blade affiche déjà des données, quelle est la différence ?

Blade s'exécute **sur le serveur**, une seule fois par requête : il fabrique le HTML, l'envoie au navigateur, et son travail est terminé. Pour voir un changement, il faut recharger toute la page.

VueJS s'exécute **dans le navigateur**, et reste actif tant que la page est ouverte. Quand une donnée change, il modifie seulement la partie de la page concernée, sans rechargement.

Les deux dernières lignes du tableau n'ont donc pas d'équivalent Blade : réagir à un clic ou à une saisie se passe dans le navigateur, quand Blade a fini depuis longtemps.

:::

Pas de `npm`, pas de Vite : la boutique est un simple dossier de fichiers HTML. Mais ce dossier ne va **pas** dans le projet Laravel. La boutique est un client, au même titre qu'une application mobile : elle vit à côté, dans son propre dossier, et ne connaît de Laravel que l'adresse de son API. Pour le style, nous utilisons [Pico CSS](https://picocss.com/) : une balise `<link>` et vos balises HTML sont présentables sans écrire de CSS.

### Une page par fonctionnalité

On pourrait tout empiler dans une seule page, mais le `setup()` finirait à plusieurs centaines de lignes. Nous allons plutôt faire une page par fonctionnalité : chacune a son propre code et n'appelle que les routes dont elle a besoin.

```
ma-boutique/
├── api/                  → le projet Laravel (le serveur)
└── client/               → la boutique VueJS (le client)
    ├── liste.html        → GET /api/produits            (la liste des produits)
    ├── produit.html      → GET /api/produits/{id}       (le détail, et le bouton « Commander »)
    ├── ajouter.html      → POST /api/produits           (le formulaire d'ajout)
    ├── commandes.html    → GET et DELETE /api/commandes (les commandes d'un client)
    └── commun.js         → ce qui sert à plusieurs pages (l'adresse de l'API, des fonctions)
```

Vous connaissez déjà ça avec Blade : une vue par écran. Et quand un bug se cache sur « Mes commandes », vous savez où chercher. Les pages se suivent grâce à un menu, identique en haut de chacune.

Nous les créerons au fil des routes : `liste.html` tout de suite, les autres plus tard dans le TP.

### La page de départ

Créez le dossier `client/` dans `ma-boutique/`, **à côté** de `api/` et surtout pas dedans (voir l'arborescence ci-dessus). C'est un projet à part entière : donnez-lui son propre dépôt Git.

```sh
# Depuis le dossier ma-boutique/
mkdir client
cd client
git init
```

Ouvrez ce dossier dans votre éditeur, puis créez le fichier `liste.html` avec le contenu suivant :

```html
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Produits - Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
    <style>
      .produits { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 1rem; }
    </style>
  </head>
  <body>
    <nav class="container">
      <ul><li><strong>Ma boutique</strong></li></ul>
      <ul>
        <li><a href="liste.html" aria-current="page">Produits</a></li>
        <li><a href="ajouter.html">Ajouter un produit</a></li>
        <li><a href="commandes.html">Mes commandes</a></li>
      </ul>
    </nav>

    <main class="container" id="app">
      <h1>Nos produits</h1>
    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";

      createApp({
        setup() {
          const produits = ref([]);

          console.log("Ding ! 🍪 Votre code fonctionne !");

          return { produits };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

Quelques explications sur ce code :

- Le `<nav>` est le menu de la boutique. Il est en HTML simple, hors de l'application VueJS. `aria-current="page"` indique la page en cours (Pico la met en valeur).
- `import` charge VueJS depuis le CDN. C'est la syntaxe des modules JavaScript, d'où le `type="module"` sur la balise `<script>`.
- `setup()` est exécutée une seule fois, au démarrage de l'application, donc à chaque chargement de la page.
- `ref([])` crée une donnée **réactive** (ici une liste de produits, vide pour l'instant) : quand elle change, VueJS met la page à jour tout seul.
- Le `return` décide de ce que le template (le HTML dans `#app`) a le droit d'utiliser. Ce qui n'est pas dans le `return` n'existe pas pour le template.
- `mount("#app")` relie l'application à la balise `<main id="app">`.

La règle `.produits` servira à afficher les produits en grille.

### Lancer la boutique

La boutique a besoin de son propre serveur web, qui envoie ses fichiers au navigateur. Pas besoin d'installer quoi que ce soit : PHP en contient un. Ouvrez un **second terminal**, placez-vous dans le dossier `client/` et lancez :

```sh
php -S localhost:5500
```

`php -S` démarre le serveur web intégré à PHP, qui sert les fichiers du dossier courant tels quels. Nous n'écrirons pas une ligne de PHP dans la boutique : c'est juste un serveur pratique, puisque PHP est déjà installé.

Vous avez maintenant deux terminaux, à laisser ouverts pendant tout le TP :

| Terminal | Dossier               | Commande                  | Adresse                 | Rôle                |
| -------- | --------------------- | ------------------------- | ----------------------- | ------------------- |
| 1        | `ma-boutique/api/`    | `php artisan serve`       | `http://localhost:8000` | L'API (le serveur)  |
| 2        | `ma-boutique/client/` | `php -S localhost:5500`   | `http://localhost:5500` | La boutique (le client) |

Tout est en place. Mais que se passe-t-il exactement quand vous ouvrez une page de la boutique ?

![Deux dossiers, deux serveurs : l'API et son client](./ressources/api_organisation.svg)

Le navigateur récupère les pages auprès du serveur du client (①). Le JavaScript de ces pages appelle ensuite l'API, sur l'autre serveur (②), qui répond en JSON (③). Nous reviendrons sur l'en-tête `Access-Control-Allow-Origin` un peu plus loin.

::: tip Vous utilisez VSCode ?

L'extension [Live Server](https://marketplace.visualstudio.com/items?itemName=ritwickdey.LiveServer) remplace le second terminal : clic droit sur `liste.html`, « Open with Live Server ». Elle utilise aussi le port `5500`, et recharge la page à chaque enregistrement.

:::

Ouvrez `http://localhost:5500/liste.html` : le menu et le titre « Nos produits » s'affichent, et la console du navigateur (<kbd>F12</kbd>) montre `Ding ! 🍪 Votre code fonctionne !`.

::: tip Point de contrôle

- La page s'affiche sur `http://localhost:5500/liste.html`, avec le message dans la console.
- `http://localhost:5500` tout court répond une 404 : le serveur cherche un fichier `index.html`, que nous n'avons pas. C'est normal.
- Les liens « Ajouter un produit » et « Mes commandes » mènent aussi à une 404 : ces pages n'existent pas encore.

:::

### Afficher les produits

Première utilisation de notre API : la route `GET /api/produits`. La boutique et l'API ne sont pas sur le même serveur, les `fetch` ont donc besoin de l'adresse complète : `http://localhost:8000/api`. Elle va se retrouver dans une dizaine d'appels, répartis sur quatre pages. Le plus simple est de l'écrire une seule fois, dans un fichier que toutes les pages importent. Créez `commun.js`, à côté de `liste.html` :

```js
// Ce qui sert à plusieurs pages de la boutique

// L'adresse de l'API : le seul endroit à changer si elle déménage
export const API = "http://localhost:8000/api";
```

`export` rend la constante visible des autres fichiers, qui l'importent comme nous importons déjà VueJS. Dans `liste.html`, juste sous l'import de VueJS, ajoutez :

```js
import { API } from "./commun.js";
```

::: tip Que se passe-t-il derrière ?

Le `./` de `"./commun.js"` veut dire « à côté de la page » : le navigateur télécharge `http://localhost:5500/commun.js`, comme il télécharge VueJS depuis le CDN. Vous le verrez passer dans l'onglet **Réseau**. L'import ne fonctionne que dans un `<script type="module">`.

:::

Dans `setup()`, on ajoute maintenant une fonction `chargerProduits` et on l'appelle tout de suite :

```js
setup() {
  const produits = ref([]);

  function chargerProduits() {
    fetch(API + "/produits")
      .then((response) => response.json())
      .then((data) => (produits.value = data));
  }

  console.log("Ding ! 🍪 Votre code fonctionne !");
  chargerProduits();

  return { produits };
},
```

`API + "/produits"` donne `http://localhost:8000/api/produits` : l'adresse que vous avez testée dans Postman. Le JSON renvoyé par `ProduitsController::liste()` arrive dans `produits.value`.

::: tip Une `ref`, c'est une boîte

`produits` est la boîte, `produits.value` est ce qu'il y a dedans. Dans `setup()`, on ne remplace jamais la boîte (elle est déclarée avec `const`), on change son contenu : `produits.value = data`. C'est en surveillant ce contenu que VueJS sait quand mettre la page à jour.

Dans le template, VueJS ouvre la boîte pour vous : on écrit simplement `produits`, sans `.value`.

:::

Il ne reste qu'à afficher la liste. Dans `<main>`, sous le titre, ajoutez :

```html
<div class="produits">
  <article v-for="produit in produits" :key="produit.id">
    <img :src="produit.lien_image" :alt="produit.nom" />
    <h3>{{ produit.nom }}</h3>
    <p>{{ produit.prix }} € HT</p>
  </article>
</div>
```

Ligne par ligne :

- `v-for="produit in produits"` répète la balise `<article>` (et tout son contenu) pour chaque élément de la liste `produits`, comme un `@foreach` en Blade. À l'intérieur, `produit` désigne le produit en cours.
- `:key="produit.id"` donne à chaque carte un identifiant unique. Quand la liste change, VueJS s'en sert pour savoir quelle carte correspond à quel produit. Prenez l'habitude de toujours l'écrire avec un `v-for`.
- `:src` et `:alt` : le `:` devant un attribut veut dire « ce qui suit est du JavaScript, calcule-le ». L'image prend donc la valeur de `produit.lien_image`.
- <code v-pre>{{ produit.nom }}</code> affiche une valeur dans le texte, comme en Blade.

Les noms utilisés (`nom`, `lien_image`, `prix`) sont ceux des colonnes de votre table `produits` : c'est le JSON de l'API qui décide de ce que vous pouvez afficher.

::: details Question : pourquoi `:src` et pas simplement `src` ?

Sans le `:`, l'attribut garde sa valeur telle quelle : le navigateur cherche une image dont l'adresse est le texte `produit.lien_image`. Essayez ! L'image est cassée, et l'onglet **Réseau** montre une requête vers `http://localhost:5500/produit.lien_image`, en erreur 404.

Avec le `:`, VueJS calcule `produit.lien_image` et met le résultat (l'URL de l'image) dans l'attribut. N'oubliez pas de remettre le `:` après l'essai.

:::

::: details Question : pourquoi une constante `API`, et pas l'adresse écrite dans chaque `fetch` ?

À la fin du TP, la boutique fera une dizaine d'appels à l'API, répartis dans quatre pages. Le jour où l'API est mise en ligne, sur `https://api.ma-boutique.fr` par exemple, il suffit de changer une ligne de `commun.js` au lieu de chercher chaque `fetch`.

:::

Rechargez la page.

::: tip Point de contrôle

La page affiche vos produits avec leur image. Dans l'onglet **Réseau** des outils de développement, la requête vers `http://localhost:8000/api/produits` passe avec sa réponse JSON : c'est la même que dans Postman.

:::

::: details Ça ne fonctionne pas ? Les erreurs classiques

Le réflexe : ouvrez la console (<kbd>F12</kbd>). VueJS y explique presque toujours ce qui ne va pas.

| Ce que vous voyez                                                                                     | La cause                                                                                                             |
| ----------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| La page affiche <code v-pre>{{ produit.nom }}</code> tel quel, avec les accolades                      | VueJS n'a pas démarré : une erreur dans le `<script>` l'en a empêché (faute de frappe, fichier importé introuvable…). La console vous dit laquelle. |
| `[Vue warn]: Property "produits" was accessed during render but is not defined on instance.`          | Le template utilise `produits`, mais vous l'avez oublié dans le `return`.                                            |
| `TypeError: Assignment to constant variable.`                                                         | Vous avez écrit `produits = data` au lieu de `produits.value = data` : vous essayez de remplacer la boîte.          |
| Aucun produit, et une erreur 404 ou 500 sur `/api/produits` dans l'onglet **Réseau**                   | Le problème est côté Laravel : testez la route dans Postman.                                                         |
| `net::ERR_CONNECTION_REFUSED` et `TypeError: Failed to fetch`                                          | Le serveur Laravel ne tourne pas : relancez `php artisan serve` dans le premier terminal.                           |
| `… has been blocked by CORS policy …`                                                                  | Laravel refuse l'origine de la page. Voir la partie « Deux serveurs, deux origines : CORS » juste après.            |
| `404 (Not Found)` sur `favicon.ico`                                                                    | Sans importance : le navigateur cherche l'icône de l'onglet, la boutique n'en a pas.                                 |

:::

::: tip Expérience : qui met la page à jour ?

Juste sous le titre `<h1>`, ajoutez temporairement ce bouton :

```html
<button @click="produits = []">Vider</button>
```

`@click` exécute le code indiqué quand on clique sur le bouton. Ici, il remplace la liste des produits par une liste vide. Cliquez : toutes les cartes disparaissent.

Rechargez la page : les produits reviennent.

:::

::: details Question : qui a retiré les cartes de la page ? Et pourquoi reviennent-elles ?

Vous n'avez écrit aucune ligne qui retire une carte. Vous avez juste changé la **donnée** `produits` : VueJS a vu qu'elle était vide et a supprimé les cartes de la page.

Au rechargement, `setup()` s'exécute à nouveau et redemande les produits à l'API. Le bouton n'a vidé que la donnée de la page : la base de données, elle, n'a pas bougé.

Vous pouvez supprimer le bouton « Vider ».

:::

### Deux serveurs, deux origines : CORS

Votre boutique fonctionne, mais deux serveurs y participent : la page vient de `http://localhost:5500`, les produits de `http://localhost:8000`. Pour le navigateur, ce sont deux **origines** différentes. Une origine, c'est le trio protocole, nom de domaine et port : il suffit que l'un des trois change.

| Adresse                                | Même origine que `http://localhost:5500` ?               |
| -------------------------------------- | -------------------------------------------------------- |
| `http://localhost:5500/produit.html`   | Oui                                                      |
| `http://localhost:8000/api/produits`   | Non : le port change                                     |
| `https://localhost:5500/liste.html`    | Non : le protocole change                                |
| `http://127.0.0.1:5500/liste.html`     | Non : le nom change, même si c'est la même machine       |

Par sécurité, le navigateur applique une règle stricte : une page n'a pas le droit de lire la réponse venant d'une **autre** origine, sauf si cette autre origine l'autorise. Cette autorisation s'appelle **CORS** (_Cross-Origin Resource Sharing_, partage entre origines différentes). Elle passe par un en-tête de la réponse : `Access-Control-Allow-Origin`.

Pourtant votre boutique fonctionne. Qui l'a autorisée ?

::: details Question : qui a autorisé la boutique à lire l'API ?

Laravel. Dans l'onglet **Réseau**, cliquez sur la requête vers `produits`, puis regardez les en-têtes de la réponse :

```
Access-Control-Allow-Origin: *
```

Le `*` veut dire « toutes les origines ». Depuis Laravel 11, c'est la règle par défaut pour toutes les routes `api/*` : rien à activer, une API est faite pour être appelée par des clients installés ailleurs.

:::

#### Expérience : fermer la porte

Pour voir CORS à l'œuvre, nous allons autoriser une autre origine que la nôtre. Ouvrez un troisième terminal dans `api/` (les deux serveurs continuent de tourner) :

```sh
php artisan config:publish cors
```

La commande crée `config/cors.php` : la configuration par défaut, que vous pouvez maintenant modifier. Ouvrez-le et remplacez la ligne `allowed_origins` :

```php
'allowed_origins' => ['https://ma-boutique.fr'],
```

Rechargez `liste.html`, console ouverte (si rien ne change, arrêtez et relancez `php artisan serve`). Plus aucun produit, et ce message :

```
Access to fetch at 'http://localhost:8000/api/produits' from origin 'http://localhost:5500'
has been blocked by CORS policy: The 'Access-Control-Allow-Origin' header has a value
'https://ma-boutique.fr' that is not equal to the supplied origin.
```

Maintenant, regardez le terminal de `php artisan serve` : la requête `/api/produits` y apparaît, Laravel l'a bien reçue et y a répondu. Testez aussi la route dans Postman : tout fonctionne.

::: details Question : alors, CORS protège-t-il l'API ?

Non. Le serveur a reçu la requête et a répondu, c'est le **navigateur** qui a refusé de donner la réponse à la page. Postman, `curl` ou une application mobile ne sont pas des navigateurs : ils ignorent cette règle.

CORS protège les **visiteurs** : un site malveillant ouvert dans un onglet ne peut pas lire en douce les données d'une API sur laquelle vous êtes connecté dans un autre onglet. Pour protéger l'API elle-même, il faut l'authentification : c'est le rôle de Sanctum, en fin de TP.

:::

Rouvrez la porte, mais seulement pour votre boutique :

```php
'allowed_origins' => ['http://localhost:5500'],
```

Rechargez : les produits reviennent, et l'en-tête de la réponse vaut maintenant `Access-Control-Allow-Origin: http://localhost:5500`. C'est la bonne pratique en production : lister les vraies origines de ses clients web plutôt que `*`. Le jour où la boutique passera sous Vite (port `5173`), il faudra ajouter son origine dans cette liste.

::: tip Point de contrôle

- Avec `https://ma-boutique.fr`, la console affiche l'erreur CORS et la page reste vide.
- Avec `http://localhost:5500`, les produits s'affichent.
- Ouvrez `http://127.0.0.1:5500/liste.html` : selon votre système, la page ne s'ouvre pas du tout, ou s'ouvre avec l'erreur CORS, car `127.0.0.1` n'est pas `localhost` pour le navigateur. Utilisez toujours `localhost`.

:::

Une dernière expérience, pour comprendre pourquoi la boutique a besoin de son propre serveur.

::: details Question : et si on ouvrait `liste.html` en double-cliquant dessus ?

Essayez ! L'adresse de la page commence alors par `file://`, et la page affiche <code v-pre>{{ produit.nom }}</code> tel quel. La console explique pourquoi :

```
Access to script at 'file:///…/client/commun.js' from origin 'null' has been blocked by CORS policy:
Cross origin requests are only supported for protocol schemes: … http, https, …
```

Une page ouverte depuis le disque n'a pas de vraie origine (`null`), et le navigateur refuse qu'elle importe un autre fichier, même voisin. Sans `commun.js`, VueJS ne démarre pas. C'est pour cela que la boutique a besoin d'un serveur web, même tout simple.

:::

### Le prix TTC

Votre API renvoie un prix HT et un taux de TVA. Le prix TTC, c'est un calcul, donc il se fait en JavaScript, dans une fonction appelée depuis le template.

Deux pages auront besoin de ce calcul : la liste, puis le détail du produit. Recopiée de page en page, la fonction double le travail à chaque correction. Ajoutez-la donc dans `commun.js`, sous la constante `API` :

```js
export function prixTTC(produit) {
  // à vous d'écrire le calcul
}
```

Dans `liste.html`, l'import récupère maintenant les deux :

```js
import { API, prixTTC } from "./commun.js";
```

C'est à vous de jouer ! En trois temps :

1. Dans `commun.js`, complétez `prixTTC(produit)` pour qu'elle retourne le prix TTC avec deux décimales.
2. Dans `liste.html`, ajoutez `prixTTC` au `return` de `setup()`. Elle vient d'un autre fichier, mais pour le template la règle ne change pas : pas dans le `return`, pas utilisable.
3. Dans le template, remplacez le prix HT par <code v-pre>{{ prixTTC(produit) }} € TTC</code>. Entre les accolades, on peut écrire du JavaScript, et donc appeler une fonction.

::: details Coup de pouce : la formule

Prix TTC = prix HT × (1 + TVA / 100). Par exemple, 100 € HT avec une TVA de 20 % : 100 × 1,2 = 120 € TTC.

Pour les deux décimales, les nombres JavaScript ont une méthode `toFixed(2)`.

:::

::: details Voir l'une des solutions possibles

Dans `commun.js` :

```js
export function prixTTC(produit) {
  return (produit.prix * (1 + produit.tva / 100)).toFixed(2);
}
```

Dans `liste.html` :

```js
return { produits, prixTTC };
```

`toFixed(2)` arrondit à deux décimales. Elle transforme aussi le nombre en texte, ce qui convient très bien à l'affichage.

:::

### Point étape : Git

Et Git ? Vous avez oublié de faire un commit ? Pas de panique, vous pouvez toujours faire un commit avec les fichiers modifiés. Vous avez maintenant **deux** projets, donc deux dépôts : un commit dans chacun.

```sh
# Dans api/
git add .
git commit -m "Ajout de la liste des produits"

# Dans client/
git add .
git commit -m "Ajout de la liste des produits"
```

Ce sera le cas à chaque point étape : un commit côté API, un commit côté boutique.

## Le détail d'un produit

### La route du détail

Nous allons maintenant ajouter la route qui va nous permettre de récupérer un produit en particulier. Pour cela nous allons utiliser la méthode `find()` qui permet de récupérer un produit en particulier. Cette méthode prend en paramètre l'identifiant du produit.

Je vous laisse écrire la route et la méthode dans le contrôleur.

::: tip Rappel

Pour récupérer un produit en particulier, il faut utiliser la méthode `find()`. Exemple pour récupérer le produit avec l'identifiant 1 :

```php
Produit::find(1);
```

Pour passer un paramètre à une route, il faut utiliser les accolades. Exemple pour une route qui prend un paramètre `id` :

```php
Route::get('/produits/{id}', [ProduitsController::class, "detail"]);
```

Le paramètre `id` sera accessible dans la méthode `detail` du contrôleur.

```php
function detail($id){
    // Code permettant d'obtenir le produit avec l'identifiant $id (find($id))
}
```

:::

C'est à vous, je vous laisse écrire le code et tester :

- Créez la route.
- Créez la méthode dans le contrôleur.
- Testez avec Postman (ou un navigateur).

![Un seul produit, en JSON](./ressources/api_produit_detail.png)

### La page produit.html

Votre route `GET /api/produits/{id}` fonctionne ? Utilisons-la dans une nouvelle page de la boutique : `produit.html`, qui affiche **un** produit. Pour savoir lequel, la page reçoit l'identifiant dans son adresse : `produit.html?id=3` affiche le produit 3.

#### 1. Le lien « Voir »

Commencez par la liste. Dans chaque carte de `liste.html`, sous le prix, ajoutez un lien vers la page du produit :

```html
<a :href="'produit.html?id=' + produit.id" role="button">Voir</a>
```

Encore un `:` devant l'attribut : l'adresse du lien est calculée pour chaque carte. Pour le produit 3, elle vaut `produit.html?id=3`. `role="button"` demande simplement à Pico de dessiner le lien comme un bouton.

Cliquez sur « Voir » : vous obtenez une 404, c'est normal, la page n'existe pas encore. Mais regardez la barre d'adresse : l'identifiant du produit y est bien.

#### 2. La page

Créez `produit.html` (dans `client/`) avec le contenu suivant. Vous y retrouvez le même `<head>` et le même menu que dans `liste.html` (sans `aria-current` : cette page n'a pas d'entrée dans le menu).

```html
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Produit - Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
  </head>
  <body>
    <nav class="container">
      <ul><li><strong>Ma boutique</strong></li></ul>
      <ul>
        <li><a href="liste.html">Produits</a></li>
        <li><a href="ajouter.html">Ajouter un produit</a></li>
        <li><a href="commandes.html">Mes commandes</a></li>
      </ul>
    </nav>

    <main class="container" id="app">
      <!-- 👉 À vous : l'affichage du produit -->
    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";
      import { API, prixTTC } from "./commun.js";

      createApp({
        setup() {
          const produit = ref(null);

          // produit.html?id=3 : on lit le 3 dans l'adresse de la page
          const id = new URLSearchParams(window.location.search).get("id");

          fetch(API + "/produits/" + id)
            .then((response) => response.json())
            .then((data) => (produit.value = data));

          return { produit, prixTTC };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

Ce qui est nouveau :

- `ref(null)` : cette fois la boîte contient un seul produit, et elle est vide (`null`) tant que l'API n'a pas répondu.
- `window.location.search` contient la fin de l'adresse de la page (`?id=3`), et `URLSearchParams` sait en extraire chaque paramètre. C'est l'équivalent de `$request->id` côté Laravel.
- Le `fetch` est le même que dans la liste (avec `API`, importée de `commun.js` comme `prixTTC`), et l'identifiant au bout de l'URL : c'est votre route `GET /api/produits/{id}`.

#### 3. L'affichage

C'est à vous ! À la place du commentaire « 👉 À vous », écrivez l'affichage du produit :

- Un bloc `<article v-if="produit">` : il n'est affiché que lorsque `produit` contient quelque chose.
- Dedans, le nom, l'image, la description, le prix HT et le prix TTC. Inspirez-vous de la carte de `liste.html` : c'est le même produit, avec la description en plus.
- Un lien « Retour à la liste » (`<a href="liste.html" role="button" class="secondary">`).

::: details Question : à quoi sert le `v-if` ? Essayez sans !

Retirez le `v-if` et rechargez, console ouverte. Le produit finit bien par s'afficher… mais la console montre une erreur : `TypeError: Cannot read properties of null (reading 'nom')`.

Au tout premier affichage, la réponse de l'API n'est pas encore arrivée (c'est l'asynchrone) : `produit` vaut `null`, et `null.nom` n'existe pas. Ce premier affichage plante. Quelques millisecondes plus tard, la réponse arrive, `produit.value` change, VueJS réaffiche la page, et cette fois tout va bien. La page fonctionne « par chance », avec une erreur à chaque chargement.

Le `v-if` règle le problème proprement : tant que `produit` est vide, VueJS n'affiche pas le bloc. Remettez-le.

:::

::: details Voir l'une des solutions possibles

```html
<main class="container" id="app">
  <article v-if="produit">
    <header><h1>{{ produit.nom }}</h1></header>
    <img :src="produit.lien_image" :alt="produit.nom" />
    <p>{{ produit.description }}</p>
    <p>{{ produit.prix }} € HT, soit <strong>{{ prixTTC(produit) }} € TTC</strong></p>
    <footer>
      <a href="liste.html" role="button" class="secondary">Retour à la liste</a>
    </footer>
  </article>
</main>
```

:::

::: tip Point de contrôle

Depuis la liste, « Voir » ouvre `produit.html?id=…` avec le bon produit. Changez l'`id` à la main dans la barre d'adresse : la page affiche un autre produit. Dans l'onglet **Réseau**, la requête vers `/api/produits/…` part bien.

:::

::: details Question : nous avions déjà le produit dans la liste, pourquoi rappeler l'API ?

Parce que `produit.html` est une nouvelle page : en changeant de page, le navigateur repart de zéro, la `ref` `produits` de la liste n'existe plus. La page ne connaît que l'`id` reçu dans son adresse, elle doit donc demander le reste à l'API.

C'est aussi ce qui permet de mettre la page en favori ou d'envoyer le lien à quelqu'un : `produit.html?id=3` fonctionne tout seul. Et dans une vraie application, la liste ne contient souvent qu'un résumé (nom, prix, vignette) alors que la route de détail renvoie bien plus d'informations (avis, stock, photos…).

:::

N'oubliez pas de faire un commit si tout fonctionne.

## Ajouter un produit

Nous allons maintenant créer une route qui va nous permettre de créer un nouveau produit. Pour cela nous allons utiliser la méthode `create()` qui permet de créer un nouveau produit. Cette méthode prend en paramètre un tableau associatif qui contient les données du produit.

### 1. Créer la route

Pour créer une route, il faut utiliser la méthode `post()` de la classe `Route`. Cette méthode prend en paramètre l'URL et la méthode du contrôleur à appeler.

```php
Route::post('/produits', [ProduitsController::class, "ajouter"]);
```

### 2. Créer la méthode

Ajouter la méthode `ajouter` dans le contrôleur `ProduitsController`.

```php
function ajouter(Request $request){
    $produit = new Produit();
    $produit->nom = $request->nom;
    $produit->description = $request->description;
    $produit->lien_image = $request->lien_image;
    $produit->prix = $request->prix;
    $produit->tva = $request->tva;
    $produit->save();
    return response()->json($produit);
}
```

Cette méthode va créer un nouveau produit et le retourner en JSON. Pour cela nous utilisons la méthode `response()->json($produit)` qui prend en paramètre le produit à retourner.

Pour la création d'un produit, nous créons un nouveau produit et nous lui assignons les valeurs des champs. Pour récupérer les valeurs des champs, nous utilisons la variable `$request` qui contient les données envoyées par le client. Pour récupérer une valeur.

### 3. Tester

Pour tester, vous devrez utiliser Postman. À votre avis pourquoi ?

Nous allons le réaliser ensemble, mais si vous le souhaitez, voilà la procédure :

- Créez une nouvelle requête
- Dans la barre d'adresse, tapez `http://localhost:8000/api/produits`
- Dans la partie, `Body` sélectionnez `raw` et `JSON`
- Dans la partie, `Body` tapez les données du produit à créer
- Cliquez sur le bouton `Send`

Vous devriez voir une réponse de type `200` et le produit créé en JSON (avec son `id`, attribué par la base) :

![La requête POST et sa réponse dans un client HTTP](./ressources/api_postman_like.png)

L'équivalent avec `curl` :

```sh
curl -i -X POST http://localhost:8000/api/produits \
     -H "Content-Type: application/json" \
     -d '{"nom":"Clavier mécanique","description":"Un clavier pour développeur","lien_image":"https://picsum.photos/200/300","prix":89.90,"tva":20}'
```

```
HTTP/1.1 200 OK
{"nom":"Clavier mécanique","description":"Un clavier pour développeur","lien_image":"https://picsum.photos/200/300","prix":89.9,"tva":20,"id":21}
```

### La page ajouter.html

Jusqu'ici nous n'avons fait que lire (`GET`). Créer un produit demande d'envoyer des données : `POST /api/produits` avec un corps en JSON, comme dans Postman. Avec `fetch` cela se passe dans un second paramètre :

```js
fetch(API + "/produits", {
  method: "POST",
  headers: { "Content-Type": "application/json", Accept: "application/json" },
  body: JSON.stringify(nouveauProduit.value),
})
```

Décortiquons ces quelques lignes :

- `method` : le verbe HTTP (`GET` par défaut, d'où son absence jusqu'ici).
- `Content-Type` : « je vous envoie du JSON ». Sans lui, `$request->nom` serait vide côté Laravel.
- `Accept` : « je veux du JSON en retour ». En cas d'erreur de validation, Laravel répondra en JSON au lieu de tenter une redirection.
- `body` : les données, transformées en texte JSON par `JSON.stringify`.

Le formulaire aura sa propre page, `ajouter.html`, celle du lien « Ajouter un produit » du menu. Nous la construisons en deux temps : le formulaire, puis l'envoi à l'API.

#### 1. La page et son formulaire

Créez `ajouter.html` avec le contenu suivant. Cette fois, c'est le lien « Ajouter un produit » du menu qui porte `aria-current="page"`.

```html
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Ajouter un produit - Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
  </head>
  <body>
    <nav class="container">
      <ul><li><strong>Ma boutique</strong></li></ul>
      <ul>
        <li><a href="liste.html">Produits</a></li>
        <li><a href="ajouter.html" aria-current="page">Ajouter un produit</a></li>
        <li><a href="commandes.html">Mes commandes</a></li>
      </ul>
    </nav>

    <main class="container" id="app">
      <h1>Ajouter un produit</h1>
      <form @submit.prevent="ajouterProduit">
        <input v-model="nouveauProduit.nom" placeholder="Nom" required />
        <input v-model="nouveauProduit.description" placeholder="Description" required />
        <input v-model="nouveauProduit.lien_image" placeholder="Lien de l'image" required />
        <div class="grid">
          <input v-model.number="nouveauProduit.prix" type="number" step="0.01" placeholder="Prix HT" required />
          <input v-model.number="nouveauProduit.tva" type="number" step="0.01" placeholder="TVA (%)" required />
        </div>
        <button type="submit">Ajouter</button>
      </form>
    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";
      import { API } from "./commun.js";

      createApp({
        setup() {
          const nouveauProduit = ref({ nom: "", description: "", lien_image: "https://picsum.photos/300/200", prix: null, tva: 20 });

          function ajouterProduit() {
            // 👉 À vous : envoyer nouveauProduit.value à l'API, puis afficher le produit créé
          }

          return { nouveauProduit, ajouterProduit };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

Ce qui est nouveau :

- `nouveauProduit` est une `ref` qui contient un objet : un champ par colonne de la table `produits`. Le lien de l'image et la TVA ont une valeur par défaut, pour aller plus vite pendant vos tests.
- `v-model="nouveauProduit.nom"` relie le champ de saisie à la donnée `nouveauProduit.nom`, dans les deux sens. Ce que vous tapez arrive dans la donnée ; ce qui est dans la donnée s'affiche dans le champ.
- `v-model.number` fait la même chose, mais convertit la saisie en nombre. Sans lui, le prix partirait à l'API comme du texte (`"89.90"` au lieu de `89.9`).
- `@submit.prevent="ajouterProduit"` appelle la fonction `ajouterProduit` quand le formulaire est validé. Le `.prevent` empêche le comportement normal d'un formulaire : sans lui, le navigateur enverrait le formulaire « à l'ancienne » et rechargerait la page.

::: tip Expérience : voir `v-model` travailler

Juste après la balise `</form>`, ajoutez temporairement :

```html
<pre>{{ nouveauProduit }}</pre>
```

Tapez un nom de produit, puis un prix : l'objet affiché sous le formulaire change à chaque lettre.

![v-model : la donnée suit la saisie](./ressources/api_vue_vmodel.png)

:::

::: details Question : dans quel sens va l'information ?

Dans les deux sens, c'est ce que l'on appelle une liaison **bidirectionnelle**.

- Du champ vers la donnée : quand vous tapez, `nouveauProduit.nom` change (le `<pre>` le prouve).
- De la donnée vers le champ : au chargement, les champs « Lien de l'image » et « TVA » sont déjà remplis. Personne ne les a tapés, ils viennent des valeurs de départ de la `ref`.

Remarquez aussi le `"prix": null` tant que le champ est vide, puis un nombre (sans guillemets) dès que vous tapez : c'est le `.number`.

Vous pouvez retirer le `<pre>`.

:::

#### 2. L'envoi à l'API

Le formulaire est prêt et `nouveauProduit` contient tout ce qu'il faut. C'est à vous ! Complétez la fonction `ajouterProduit` :

1. Envoyez `nouveauProduit.value` à l'API : c'est l'appel `fetch` en `POST` présenté juste au-dessus, à recopier tel quel.
2. Ajoutez un premier `.then` qui lit le JSON de la réponse, comme dans la liste.
3. Dans un second `.then`, envoyez le visiteur sur la page du produit qui vient d'être créé : `window.location.href = "produit.html?id=" + data.id`.

`window.location.href` est l'adresse de la page : la changer revient à cliquer sur un lien.

::: details Voir l'une des solutions possibles

```js
function ajouterProduit() {
  fetch(API + "/produits", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(nouveauProduit.value),
  })
    .then((response) => response.json())
    .then((data) => (window.location.href = "produit.html?id=" + data.id));
}
```

Cette page n'importe que `API` de `commun.js` : elle n'affiche aucun prix TTC.

:::

::: details Question : pourquoi `data.id`, et pas un identifiant tiré du formulaire ?

Le formulaire ne connaît pas l'identifiant du nouveau produit : c'est la base de données qui l'attribue, au moment de l'enregistrement. L'API le renvoie dans sa réponse (vous l'avez vu dans Postman), et c'est grâce à lui que la page `produit.html` peut afficher le produit créé.

C'est aussi pour cela que la redirection est **dans** le `.then` : avant la réponse, l'identifiant n'existe pas encore.

:::

Testez depuis votre page.

::: tip Point de contrôle

Ajoutez un produit depuis `ajouter.html` : vous arrivez sur `produit.html?id=…`, qui affiche le produit créé avec son prix TTC. Retournez sur la liste par le menu : il y est, donc bien en base de données.

:::

::: details Question : dans l'onglet Réseau, deux requêtes pour un seul envoi ?

Juste avant le `POST`, une requête `OPTIONS` vers la même adresse est partie (Chrome l'affiche avec le type « preflight »). C'est encore CORS : avant d'envoyer du JSON à une autre origine, le navigateur demande d'abord la permission au serveur, « acceptez-vous un `POST` avec un `Content-Type: application/json` venant de `http://localhost:5500` ? ». Laravel répond `204` avec les bons en-têtes, et seulement alors le vrai `POST` part.

Un simple `GET` n'a pas besoin de cette question préalable, un `POST` en JSON ou un `DELETE` si. Vous la reverrez avec les commandes.

:::

### Point étape : Git

Et oui encore un commit… dans les deux projets.

```sh
# Dans api/
git add .
git commit -m "Ajout de la route création d'un produit"

# Dans client/
git add .
git commit -m "Page d'ajout d'un produit"
```

::: tip pourquoi est-ce important ?
En cas de problème, vous pourrez revenir à un commit précédent et ainsi retrouver votre code.
:::

## Les commandes

Côté API, trois routes à écrire, avec de moins en moins d'aide : créer une commande, lister celles d'un client, en supprimer une. Nous les brancherons ensuite sur la boutique.

### Créer une commande

Nous allons maintenant créer une route qui va nous permettre de créer une nouvelle commande. Pour cela nous allons utiliser la méthode `ajouterCommande()` qui permet de créer une nouvelle commande.

Je vous laisse écrire le code pour cette partie. En reprenant les étapes précédentes, vous devriez pouvoir :

- Créer la route (de type `post`, URL `/commandes`).
- Créer la méthode dans le contrôleur (nom de la méthode `ajouterCommande`).
- Écrire le code pour créer une nouvelle commande.

::: tip Rappel

Une commande est composée d'un client et d'un produit. Pour créer une commande, il faut donc un identifiant de client et un identifiant de produit.

Vous pouvez les passer en paramètre de la route ou les récupérer dans le corps de la requête. Exemple :

```php
// Exemple de méthode qui prend en paramètre un identifiant de client et un identifiant de produit
function ajouterCommande($idClient, $idProduit){
    // Code permettant de créer une commande
}

// Exemple de méthode qui récupère les identifiants de client et de produit dans le corps de la requête
function ajouterCommande(Request $request){
    $idClient = $request->idClient;
    $idProduit = $request->idProduit;
    // Code permettant de créer une commande
}
```

:::

### Lister les commandes d'un client

Nous allons maintenant créer une route qui va nous permettre de lister toutes les commandes d'un client. Pour cela nous allons utiliser la méthode `commandesClient()` qui permet de lister toutes les commandes d'un client.

Je vous laisse écrire le code pour cette partie. En reprenant les étapes précédentes, vous devriez pouvoir :

- Créer la route (de type `get`, URL `/commandes/{idClient}`).
- Créer la méthode dans le contrôleur (nom de la méthode `commandesClient`).
- Écrire le code pour lister toutes les commandes d'un client.

::: danger Un instant

Où allons-nous ranger cette méthode ? Dans le contrôleur `CommandesController` ou dans le contrôleur `ClientsController` ?

- Si vous avez choisi `CommandesController`, vous avez raison.

Pourquoi ? Parce que nous listons les commandes d'un client. Donc nous devons aller chercher les commandes dans le contrôleur `CommandesController`.

En utilisant l'aide mémoire, je vous laisse créer le contrôleur `CommandesController` et la méthode `commandesClient()`.

:::

::: tip Rappel

Un client possède plusieurs commandes. Pour lister les commandes d'un client, il faut donc un identifiant de client.

Vous pouvez le passer en paramètre de la route ou le récupérer dans le corps de la requête. Exemple :

```php
// Exemple de méthode qui prend en paramètre un identifiant de client
function commandesClient($idClient){
    // Code permettant de lister les commandes d'un client
}
```

:::

#### Obtenir les commandes d'un client

Un peu d'aide pour cette partie. Pour obtenir toutes les commandes d'un client, nous allons utiliser la méthode `commandes()` qui permet de récupérer les commandes d'un client.

```php
// Exemple de méthode qui récupère toutes les commandes d'un client
function commandesClient($idClient){
    return response()->json(Client::find($idClient)->commandes()->get());
}
```

Nous passons ici par le modèle `Client` pour récupérer les commandes d'un client. Pourquoi ? Parce que nous avons défini une relation entre le modèle `Client` et le modèle `Commande`. Cette relation permet de récupérer les commandes d'un client.

Mais nous pouvons également récupérer les produits de chaque commande. Pour cela, nous allons utiliser la méthode `with()` qui permet de récupérer les produits d'une commande.

```php
// Exemple de méthode qui récupère toutes les commandes d'un client avec les produits de chaque commande
function commandesClient($idClient){
    return response()->json(Client::find($idClient)->commandes()->with('produit')->get());
}
```

Il est également possible de passer directement via le modèle `Commande` pour récupérer les commandes d'un client. Pour cela, nous allons utiliser la méthode `where()` qui permet de filtrer les résultats. Comme présenté dans la solution alternative suivante.

#### Solution alternative : passer par le modèle Commande

Un peu d'aide pour cette partie. Pour obtenir toutes les commandes d'un client, nous allons utiliser la méthode `where()` qui permet de filtrer les résultats. Cette méthode prend en paramètre le nom du champ et la valeur à filtrer.

```php
// Exemple de méthode qui récupère toutes les commandes d'un client
function commandesClient($idClient){
    return response()->json(Commande::where('id_client', $idClient)->get());
}
```

Cette méthode va nous retourner un tableau JSON contenant toutes les commandes du client. Mais ce n'est pas très pratique. Nous voudrions plutôt avoir un tableau JSON contenant les produits commandés par le client.

Pour cela nous allons utiliser la méthode `with()` qui permet de récupérer les données d'une autre table. Cette méthode prend en paramètre le nom de la table à récupérer.

```php
// Exemple de méthode qui récupère toutes les commandes d'un client
function commandesClient($idClient){
    return response()->json(Commande::where('id_client', $idClient)->with('produit')->get());
}
```

Je vous laisse observer la différence entre les deux réponses :

```
# sans with('produit')
[{"id":1,"id_client":1,"id_produit":1,"quantite":3,"date":"2026-09-12T00:00:00.000000Z"}]

# avec with('produit') : le produit est imbriqué dans chaque commande
[{"id":1,"id_client":1,"id_produit":1,"quantite":3,"date":"2026-09-12T00:00:00.000000Z",
  "produit":{"id":1,"nom":"rem quos","description":"Nobis perferendis voluptatem nulla consequatur.","lien_image":"https://picsum.photos/200/300","prix":199.11,"tva":20}}]
```

::: tip `with()`

Le `with()` permet de récupérer les données d'une autre table. Vous pouvez également déclarer le `with()` dans le modèle.

Exemple, **dans le modèle `Commande`** :

```php
$with = ['produit'];
```

En indiquant le `$with` dans le modèle, votre jointure sera automatiquement effectuée. Vous n'aurez plus besoin de passer par le `with()` dans le contrôleur. Pratique pour automatiser les jointures.

:::

::: details Qu'avez-vous observé ?

- La première réponse contient les commandes du client.
- La deuxième réponse contient les commandes du client et les produits commandés.

:::

### Supprimer une commande

Nous allons maintenant créer une route qui va nous permettre de supprimer une commande. Pour cela nous allons utiliser la méthode `supprimerCommande()` qui permet de supprimer une commande.

Je vous laisse écrire le code pour cette partie. En reprenant les étapes précédentes, vous devriez pouvoir :

- Créer la route (de type `delete`, URL `/commandes/{idCommande}`).
- Créer la méthode dans le contrôleur (nom de la méthode `supprimerCommande`).
- Écrire le code pour supprimer une commande.

::: tip Rappel

Pour supprimer une commande, il faut un identifiant de commande.

Vous pouvez le passer en paramètre de la route ou le récupérer dans le corps de la requête. Exemple :

```php
// Exemple de méthode qui prend en paramètre un identifiant de commande
function supprimerCommande($idCommande){
    // Code permettant de supprimer une commande
}
```

Eloquent nous permet de supprimer une commande en utilisant la méthode `destroy()` qui prend en paramètre l'identifiant de la commande à supprimer.

```php
// Exemple de méthode qui supprime une commande. 
// Cette méthode prend en paramètre un identifiant de commande et supprime la commande correspondante (si elle existe, sinon elle ne fait rien)

// Dans cette exemple, nous supprimons la commande dont l'identifiant est 1
Commande::destroy(1);
```

:::

### La boutique : commander et suivre ses commandes

Vous avez maintenant les trois routes des commandes. Retour à la boutique pour les utiliser, chacune à sa place :

- `POST /api/commandes` : un bouton « Commander » sur la page du produit, `produit.html`.
- `GET /api/commandes/{idClient}` et `DELETE /api/commandes/{idCommande}` : une nouvelle page, `commandes.html`, celle du lien « Mes commandes » du menu.

Nous avançons en trois étapes, en testant à chaque fois.

#### Étape 1 : se souvenir du client

La boutique n'a pas encore de connexion : le client sera choisi par un champ « Numéro de client » sur `commandes.html`. Sauf que `produit.html` aussi a besoin de ce numéro, pour commander. Et les deux pages ne partagent rien…

::: details Question : comment `produit.html` peut-elle connaître le numéro saisi sur `commandes.html` ?

Pas avec une `ref` : chaque page a sa propre application VueJS, qui repart de zéro à chaque chargement. Une `ref` disparaît dès que l'on change de page.

Il faut ranger l'information dans le navigateur, là où toutes les pages du site peuvent la relire : le `localStorage`. C'est un petit espace de stockage (clé / valeur, en texte) qui survit aux changements de page, et même à la fermeture du navigateur.

```js
localStorage.setItem("idClient", 2);   // ranger
localStorage.getItem("idClient");      // relire : "2" (du texte), ou null si rien n'a été rangé
```

:::

Comme deux pages manipulent ce numéro, ajoutez ces deux fonctions dans `commun.js` :

```js
export function lireIdClient() {
  return Number(localStorage.getItem("idClient") ?? 1);
}

export function enregistrerIdClient(id) {
  localStorage.setItem("idClient", id);
}
```

`?? 1` donne le client `1` tant qu'aucun numéro n'a été choisi, et `Number(...)` retransforme le texte en nombre.

#### Étape 2 : le bouton « Commander »

Dans `produit.html`, trois ajouts.

D'abord, l'import de `lireIdClient`, à côté de celui de `prixTTC` :

```js
import { API, prixTTC, lireIdClient } from "./commun.js";
```

Ensuite, dans `setup()`, une `ref` pour le message de confirmation et la fonction qui envoie la commande. Les deux rejoignent le `return` :

```js
const message = ref("");

function commander() {
  fetch(API + "/commandes", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ idClient: lireIdClient(), idProduit: produit.value.id, quantite: 1 }),
  })
    .then((response) => response.json())
    .then(() => (message.value = produit.value.nom + " a été commandé 🎉"));
}

return { produit, message, prixTTC, commander };
```

Vous reconnaissez le `fetch` en `POST` de la page d'ajout. Seul le corps change : c'est une commande. Attention, les noms (`idClient`, `idProduit`, `quantite`) doivent être ceux que lit votre méthode `ajouterCommande` dans Laravel (`$request->idClient`…). Si vous avez choisi d'autres noms, adaptez.

Enfin, dans le template : le bouton, dans le `<footer>` de l'article, avant « Retour à la liste », et le message, juste après la balise `</article>` :

```html
<button @click="commander">Commander</button>
```

```html
<p v-if="message">{{ message }} <a href="commandes.html">Voir mes commandes</a></p>
```

`@click="commander"` (sans parenthèses) appelle la fonction au clic, comme `@click="commander()"`. Et le message n'est affiché que s'il n'est pas vide : au départ, `message` vaut `""`.

::: details Question : pourquoi le message est-il rempli dans le `.then`, et pas juste après le `fetch` ?

Juste après le `fetch`, la requête vient de partir : la commande n'est pas encore enregistrée, et rien ne dit qu'elle le sera (serveur arrêté, client inexistant…). Annoncer « commandé 🎉 » à ce moment-là, ce serait mentir.

Dans le `.then`, la réponse du serveur est arrivée : la commande existe. C'est encore l'asynchrone : ce qui dépend de la réponse va **dans** le `.then`.

:::

::: tip Point de contrôle

Sur la page d'un produit, « Commander » affiche le message. Dans l'onglet **Réseau**, une requête `POST` vers `/api/commandes` est partie, et sa réponse contient la commande créée. Le lien « Voir mes commandes » mène encore à une 404 : c'est la prochaine étape.

:::

![Le bouton Commander sur la page d'un produit](./ressources/api_vue_detail.png)

#### Étape 3 : la page « Mes commandes »

Créez `commandes.html` avec le contenu suivant. Le numéro de client et le chargement des commandes sont prêts, il vous restera l'affichage et la suppression.

```html
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Mes commandes - Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
  </head>
  <body>
    <nav class="container">
      <ul><li><strong>Ma boutique</strong></li></ul>
      <ul>
        <li><a href="liste.html">Produits</a></li>
        <li><a href="ajouter.html">Ajouter un produit</a></li>
        <li><a href="commandes.html" aria-current="page">Mes commandes</a></li>
      </ul>
    </nav>

    <main class="container" id="app">
      <h1>Mes commandes</h1>
      <label>
        Numéro de client
        <input v-model.number="idClient" type="number" min="1" @change="changerClient" />
      </label>

      <!-- 👉 À vous : le tableau des commandes -->
    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";
      import { API, lireIdClient, enregistrerIdClient } from "./commun.js";

      createApp({
        setup() {
          const idClient = ref(lireIdClient());
          const commandes = ref([]);

          function chargerCommandes() {
            fetch(API + "/commandes/" + idClient.value)
              .then((response) => response.json())
              .then((data) => (commandes.value = data));
          }

          function changerClient() {
            enregistrerIdClient(idClient.value);
            chargerCommandes();
          }

          chargerCommandes();

          return { idClient, commandes, changerClient };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

Ce qui est nouveau :

- `idClient` démarre avec le numéro rangé dans le `localStorage`, grâce à `lireIdClient()`.
- `v-model.number="idClient"` relie le champ à cette donnée, comme dans la page d'ajout.
- `@change="changerClient"` appelle `changerClient` quand la saisie est terminée (touche <kbd>Entrée</kbd>, ou clic ailleurs). La fonction range le nouveau numéro, pour les autres pages, puis recharge les commandes.
- `chargerCommandes()` est appelée à deux endroits : à l'ouverture de la page et à chaque changement de client. Une fonction plutôt que deux copies du même `fetch` : le jour où l'URL change, il n'y a qu'un endroit à corriger.

Ouvrez « Mes commandes » : le champ affiche `1`. Les commandes sont déjà chargées (regardez l'onglet **Réseau**), mais pas encore affichées.

**À vous : le tableau.** À la place du commentaire « 👉 À vous », affichez les commandes du client dans un `<table>` : une ligne `<tr>` par commande (`v-for`), avec le nom du produit et la quantité. C'est le même principe que les cartes de la liste des produits.

::: details Coup de pouce : comment obtenir le nom du produit ?

Regardez la réponse de `/api/commandes/1` dans l'onglet **Réseau** : chaque commande contient un objet `produit`, grâce au `with('produit')` de votre contrôleur. Le nom est donc dans `commande.produit.nom`, et la quantité dans `commande.quantite`.

Si `produit` n'apparaît pas dans la réponse, revoyez la partie « Lister les commandes d'un client » : il manque le `with('produit')`.

:::

::: details Voir l'une des solutions possibles

```html
<p v-if="commandes.length === 0">Aucune commande pour ce client.</p>
<table v-else>
  <tr v-for="commande in commandes" :key="commande.id">
    <td>{{ commande.produit.nom }}</td>
    <td>x {{ commande.quantite }}</td>
  </tr>
</table>
```

`v-else` se place juste après un `v-if`, comme le `@else` de Blade : soit le message « Aucune commande », soit le tableau.

:::

**À vous : la suppression.** Dernière fonctionnalité, un bouton « Supprimer » au bout de chaque ligne :

1. Dans le `<tr>`, ajoutez une cellule avec un bouton : `<button class="outline" @click="supprimerCommande(commande.id)">Supprimer</button>`. Cette fois il y a des parenthèses : on passe l'identifiant de **cette** commande à la fonction.
2. Dans `setup()`, écrivez la fonction `supprimerCommande(id)` : un `fetch` vers `API + "/commandes/" + id` avec `method: "DELETE"`, puis, dans le `.then`, `chargerCommandes()`.
3. Ajoutez `supprimerCommande` au `return`.

::: details Voir l'une des solutions possibles

```js
function supprimerCommande(id) {
  fetch(API + "/commandes/" + id, { method: "DELETE", headers: { Accept: "application/json" } })
    .then(() => chargerCommandes());
}

return { idClient, commandes, changerClient, supprimerCommande };
```

Pas de `response.json()` ici : nous n'avons rien à lire dans la réponse, seulement à attendre qu'elle arrive.

:::

::: details Question : pourquoi recharger toute la liste après une suppression ?

Nous pourrions retirer la commande de la liste `commandes` nous-mêmes, VueJS mettrait la page à jour. Mais en rechargeant, on affiche ce que contient **vraiment** la base de données : si la suppression a échoué, la commande reste à l'écran. Une requête de plus, et plus de doute possible.

:::

![La page Mes commandes](./ressources/api_vue_commandes.png)

::: tip Point de contrôle

- Sur la page d'un produit, « Commander » affiche le message de confirmation.
- « Mes commandes » liste la commande, « Supprimer » la retire.
- Passez au client `2` sur « Mes commandes », commandez un produit, revenez sur « Mes commandes » : le champ affiche toujours `2` et la commande est là. Le numéro a bien voyagé d'une page à l'autre.

:::

Votre boutique fonctionne ? Comparez-la avec la version complète ci-dessous, un onglet par fichier. La vôtre peut être écrite autrement, elle n'en sera pas moins juste.

::::: details Voir les fichiers complets de la boutique

:::: code-group

```html [liste.html]
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Produits - Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
    <style>
      .produits { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 1rem; }
    </style>
  </head>
  <body>
    <nav class="container">
      <ul><li><strong>Ma boutique</strong></li></ul>
      <ul>
        <li><a href="liste.html" aria-current="page">Produits</a></li>
        <li><a href="ajouter.html">Ajouter un produit</a></li>
        <li><a href="commandes.html">Mes commandes</a></li>
      </ul>
    </nav>

    <main class="container" id="app">
      <h1>Nos produits</h1>

      <div class="produits">
        <article v-for="produit in produits" :key="produit.id">
          <img :src="produit.lien_image" :alt="produit.nom" />
          <h3>{{ produit.nom }}</h3>
          <p>{{ prixTTC(produit) }} € TTC</p>
          <a :href="'produit.html?id=' + produit.id" role="button">Voir</a>
        </article>
      </div>

    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";
      import { API, prixTTC } from "./commun.js";

      createApp({
        setup() {
          const produits = ref([]);

          function chargerProduits() {
            fetch(API + "/produits")
              .then((response) => response.json())
              .then((data) => (produits.value = data));
          }

          console.log("Ding ! 🍪 Votre code fonctionne !");
          chargerProduits();

          return { produits, prixTTC };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

```html [produit.html]
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Produit - Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
  </head>
  <body>
    <nav class="container">
      <ul><li><strong>Ma boutique</strong></li></ul>
      <ul>
        <li><a href="liste.html">Produits</a></li>
        <li><a href="ajouter.html">Ajouter un produit</a></li>
        <li><a href="commandes.html">Mes commandes</a></li>
      </ul>
    </nav>

    <main class="container" id="app">
      <article v-if="produit">
        <header><h1>{{ produit.nom }}</h1></header>
        <img :src="produit.lien_image" :alt="produit.nom" />
        <p>{{ produit.description }}</p>
        <p>{{ produit.prix }} € HT, soit <strong>{{ prixTTC(produit) }} € TTC</strong></p>
        <footer>
          <button @click="commander">Commander</button>
          <a href="liste.html" role="button" class="secondary">Retour à la liste</a>
        </footer>
      </article>
      <p v-if="message">{{ message }} <a href="commandes.html">Voir mes commandes</a></p>
    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";
      import { API, prixTTC, lireIdClient } from "./commun.js";

      createApp({
        setup() {
          const produit = ref(null);
          const message = ref("");

          // produit.html?id=3 : on lit le 3 dans l'adresse de la page
          const id = new URLSearchParams(window.location.search).get("id");

          fetch(API + "/produits/" + id)
            .then((response) => response.json())
            .then((data) => (produit.value = data));

          function commander() {
            fetch(API + "/commandes", {
              method: "POST",
              headers: { "Content-Type": "application/json", Accept: "application/json" },
              body: JSON.stringify({ idClient: lireIdClient(), idProduit: produit.value.id, quantite: 1 }),
            })
              .then((response) => response.json())
              .then(() => (message.value = produit.value.nom + " a été commandé 🎉"));
          }

          return { produit, message, prixTTC, commander };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

```html [ajouter.html]
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Ajouter un produit - Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
  </head>
  <body>
    <nav class="container">
      <ul><li><strong>Ma boutique</strong></li></ul>
      <ul>
        <li><a href="liste.html">Produits</a></li>
        <li><a href="ajouter.html" aria-current="page">Ajouter un produit</a></li>
        <li><a href="commandes.html">Mes commandes</a></li>
      </ul>
    </nav>

    <main class="container" id="app">
      <h1>Ajouter un produit</h1>
      <form @submit.prevent="ajouterProduit">
        <input v-model="nouveauProduit.nom" placeholder="Nom" required />
        <input v-model="nouveauProduit.description" placeholder="Description" required />
        <input v-model="nouveauProduit.lien_image" placeholder="Lien de l'image" required />
        <div class="grid">
          <input v-model.number="nouveauProduit.prix" type="number" step="0.01" placeholder="Prix HT" required />
          <input v-model.number="nouveauProduit.tva" type="number" step="0.01" placeholder="TVA (%)" required />
        </div>
        <button type="submit">Ajouter</button>
      </form>
    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";
      import { API } from "./commun.js";

      createApp({
        setup() {
          const nouveauProduit = ref({ nom: "", description: "", lien_image: "https://picsum.photos/300/200", prix: null, tva: 20 });

          function ajouterProduit() {
            fetch(API + "/produits", {
              method: "POST",
              headers: { "Content-Type": "application/json", Accept: "application/json" },
              body: JSON.stringify(nouveauProduit.value),
            })
              .then((response) => response.json())
              .then((data) => (window.location.href = "produit.html?id=" + data.id));
          }

          return { nouveauProduit, ajouterProduit };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

```html [commandes.html]
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Mes commandes - Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
  </head>
  <body>
    <nav class="container">
      <ul><li><strong>Ma boutique</strong></li></ul>
      <ul>
        <li><a href="liste.html">Produits</a></li>
        <li><a href="ajouter.html">Ajouter un produit</a></li>
        <li><a href="commandes.html" aria-current="page">Mes commandes</a></li>
      </ul>
    </nav>

    <main class="container" id="app">
      <h1>Mes commandes</h1>
      <label>
        Numéro de client
        <input v-model.number="idClient" type="number" min="1" @change="changerClient" />
      </label>
      <p v-if="commandes.length === 0">Aucune commande pour ce client.</p>
      <table v-else>
        <tr v-for="commande in commandes" :key="commande.id">
          <td>{{ commande.produit.nom }}</td>
          <td>x {{ commande.quantite }}</td>
          <td><button class="outline" @click="supprimerCommande(commande.id)">Supprimer</button></td>
        </tr>
      </table>
    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";
      import { API, lireIdClient, enregistrerIdClient } from "./commun.js";

      createApp({
        setup() {
          const idClient = ref(lireIdClient());
          const commandes = ref([]);

          function chargerCommandes() {
            fetch(API + "/commandes/" + idClient.value)
              .then((response) => response.json())
              .then((data) => (commandes.value = data));
          }

          function changerClient() {
            enregistrerIdClient(idClient.value);
            chargerCommandes();
          }

          function supprimerCommande(id) {
            fetch(API + "/commandes/" + id, { method: "DELETE", headers: { Accept: "application/json" } })
              .then(() => chargerCommandes());
          }

          chargerCommandes();

          return { idClient, commandes, changerClient, supprimerCommande };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

```js [commun.js]
// Ce qui sert à plusieurs pages de la boutique

// L'adresse de l'API : le seul endroit à changer si elle déménage
export const API = "http://localhost:8000/api";

export function prixTTC(produit) {
  return (produit.prix * (1 + produit.tva / 100)).toFixed(2);
}

export function lireIdClient() {
  return Number(localStorage.getItem("idClient") ?? 1);
}

export function enregistrerIdClient(id) {
  localStorage.setItem("idClient", id);
}
```

::::

:::::

Votre boutique est complète, c'est le moment de faire un commit (dans les deux projets).

## Les clients

Dernières routes : créer un client, puis l'authentifier. Elles se testent dans Postman, leur utilisation dans la boutique est proposée en bonus.

### Créer un client

Nous allons maintenant créer une route qui va nous permettre de créer un client. Pour cela nous allons utiliser la méthode `creerClient()` qui permet de créer un client.

Je vous laisse écrire le code pour cette partie. En reprenant les étapes précédentes, vous devriez pouvoir :

- Créer la route (de type `post`, URL `/api/client`).
- Créer la méthode dans le contrôleur (nom de la méthode `creerClient`).
- Écrire le code pour créer un client.

::: tip Rappel

Pour créer un client, il faut un nom, un prénom et un email et un mot de passe.

Vous pouvez passer ces informations en paramètre de la route ou les récupérer dans le corps de la requête. Exemple :

```php
// Exemple de méthode qui prend en paramètre un nom, un prénom, un email et un mot de passe
function creerClient(Request $request){
    // Code permettant de créer un client
    // $request->nom, $request->prenom, $request->email, $request->motDePasse
}
```

⚠️ Attention, il faut vérifier que l'email n'est pas déjà utilisé par un autre client. Si c'est le cas, il faut retourner une erreur. Il faudra également vérifier que le mot de passe fait au moins 8 caractères.

Attention également à bien hasher le mot de passe avant de l'enregistrer dans la base de données.

Pour une API, une erreur se signale par un **code de statut** et un message JSON, par exemple `422` (données invalides) :

```
HTTP/1.1 422 Unprocessable Content
{"message":"Cet email est déjà utilisé"}
```

:::

### Authentifier un client

Nous allons maintenant créer une route qui va nous permettre d'authentifier un client. Pour cela nous allons utiliser la méthode `authentifierClient()` qui permet d'authentifier un client.

Je vous laisse écrire le code pour cette partie. En reprenant les étapes précédentes, vous devriez pouvoir :

- Créer la route (de type `post`, URL `/client/authentification`).
- Créer la méthode dans le contrôleur (nom de la méthode `authentifierClient`).
- Écrire le code pour authentifier un client.
- Retourner le client authentifié.

::: tip Rappel

Pour authentifier un client, il faut un email et un mot de passe.

Vous pouvez passer ces informations en paramètre de la route ou les récupérer dans le corps de la requête. Exemple :

```php
// Exemple de méthode qui prend en paramètre un email et un mot de passe
function authentifierClient(Request $request){
    // Code permettant d'authentifier un client
    // $request->email, $request->motDePasse
}
```

Vous allez devoir utiliser password_verify() pour vérifier le mot de passe.

⚠️ N'oublier pas de retourner le client authentifié. Et en cas d'échec, un `401` :

```
HTTP/1.1 401 Unauthorized
{"message":"Identifiants invalides"}
```

:::

## Paginer la liste des produits

Votre route `GET /api/produits` renvoie **tous** les produits avec `Produit::all()`. Avec 50 produits, aucun problème. Avec 10 000 ? La requête SQL ramène toute la table, le JSON pèse plusieurs mégaoctets, et le téléphone qui l'affiche rame. Personne ne fait défiler 10 000 produits de toute façon.

La solution s'appelle la **pagination** : l'API découpe la liste en pages, et le client demande la page qu'il veut (`?page=2`).

### Le contrôleur : de all() à paginate()

Dans `ProduitsController`, remplacez `all()` par `paginate()` :

```php
function liste(){
    return response()->json(Produit::paginate(10));
}
```

C'est tout. Testez `/api/produits` puis `/api/produits?page=2` dans Postman (ou le navigateur) : vous obtenez 10 produits, puis les 10 suivants.

::: tip Que se passe-t-il derrière ?

`paginate(10)` lit tout seul le paramètre `page` de l'URL et exécute deux requêtes SQL : un `select count(*)` pour connaître le nombre total de produits, puis un `select * … limit 10 offset 10` pour ne ramener que la page demandée. Une page invalide (`?page=abc`) est ramenée à la page 1, une page trop loin (`?page=99`) renvoie une liste vide.

:::

### Lire la réponse

Regardez la réponse de plus près : ce n'est plus un tableau de produits, mais un objet. Et il y a du monde dedans !

```jsonc
{
  "current_page": 2,                // 👈 la page renvoyée
  "data": [                         // 👈 les produits de cette page
    { "id": 11, "nom": "Clé USB 64 Go", "prix": 12.5, "tva": 20, … },
    …
  ],
  "first_page_url": "http://localhost:8000/api/produits?page=1",
  "from": 11,
  "last_page": 2,                   // 👈 le numéro de la dernière page
  "last_page_url": "http://localhost:8000/api/produits?page=2",
  "links": [ … ],
  "next_page_url": null,
  "path": "http://localhost:8000/api/produits",
  "per_page": 10,
  "prev_page_url": "http://localhost:8000/api/produits?page=1",
  "to": 16,
  "total": 16
}
```

Pas de panique : Laravel renvoie de quoi construire **n'importe quelle** pagination (liens numérotés, « 11 à 16 sur 16 », URL toutes prêtes…). Pour des boutons « Précédent » et « Suivant », trois clés suffisent :

| Clé            | Rôle                                         |
| -------------- | -------------------------------------------- |
| `data`         | Les produits de la page, ceux à afficher     |
| `current_page` | La page renvoyée                             |
| `last_page`    | La dernière page, pour savoir quand s'arrêter |

Le reste, vous pouvez l'ignorer. C'est une situation que vous rencontrerez souvent avec les API des autres : on ne lit pas tout, on cherche les clés dont on a besoin.

::: details Et les autres clés, à quoi servent-elles ?

- `total`, `from`, `to`, `per_page` : afficher « Produits 11 à 16 sur 16 ».
- `next_page_url`, `prev_page_url`, `first_page_url`, `last_page_url` : des URL prêtes à appeler (`null` quand il n'y a pas de page).
- `links` : la liste des boutons d'une pagination numérotée (« « Previous », 1, 2, 3, « … », « Next » »). C'est elle qu'utilise <code v-pre>{{ $produits->links() }}</code> dans une vue Blade.

:::

### Choisir le nombre de produits par page

10 produits par page, c'est un choix du serveur. Mais le client sait mieux que nous ce qu'il peut afficher : une grille de 3 colonnes préférera 6 ou 9 produits, un téléphone peut-être 5. Laissons-le choisir avec un second paramètre, `par_page` :

```php
function liste(Request $request){
    $parPage = $request->input('par_page', 10);

    return response()->json(Produit::paginate($parPage));
}
```

`$request->input('par_page', 10)` lit le paramètre `par_page` de l'URL, et vaut `10` s'il est absent. Testez `/api/produits?par_page=3&page=2` : 3 produits, ceux de la page 2.

::: details Question : que se passe-t-il avec `?par_page=100000` ? Et avec `?par_page=abc` ?

- `?par_page=100000` renvoie toute la table en une seule page : n'importe qui peut contourner votre pagination, et nous revoilà au problème de départ.
- `?par_page=abc` provoque une erreur `500` (`Unsupported operand types: string * int`) : Laravel essaie de calculer avec du texte.

Règle d'or d'une API : **ne jamais faire confiance aux paramètres reçus**. Il faut les valider.

:::

Ajoutez la validation en début de méthode :

```php
function liste(Request $request){
    $request->validate([
        'par_page' => 'integer|min:1|max:50',
    ]);

    $parPage = $request->input('par_page', 10);

    return response()->json(Produit::paginate($parPage));
}
```

Si le paramètre ne respecte pas les règles, Laravel s'arrête là et répond lui-même une erreur `422` en JSON, sans exécuter la suite :

```
$ curl -i "http://localhost:8000/api/produits?par_page=100000"
HTTP/1.1 422 Unprocessable Content
{"message":"The par page field must not be greater than 50.","errors":{"par_page":["The par page field must not be greater than 50."]}}
```

::: tip Point de contrôle

- `/api/produits` renvoie 10 produits dans `data`, avec `current_page` à `1`.
- `/api/produits?page=2&par_page=3` renvoie 3 produits, avec `current_page` à `2`.
- `/api/produits?par_page=0`, `?par_page=100000` et `?par_page=abc` renvoient une erreur `422`.

:::

### La boutique : Précédent / Suivant

Rechargez la liste de votre boutique (`liste.html`). Plus aucun produit ! La console (<kbd>F12</kbd>) affiche `Cannot read properties of null (reading 'id')`.

::: details Question : pourquoi la boutique ne fonctionne plus ?

La page attendait un **tableau** de produits, elle reçoit maintenant un **objet**. `produits.value = data` range tout l'objet dans `produits`, et le `v-for` parcourt alors ses valeurs : `2`, le tableau `data`, des URL, `null`… Sur `null`, `produit.id` plante.

C'est le revers d'une API : changer le format d'une réponse casse **tous** ses clients (la boutique, l'application mobile…). Dans une vraie API publique, on éviterait de le faire sans prévenir.

:::

Adaptons `chargerProduits`, dans `liste.html` : elle reçoit le numéro de la page à charger, et range les trois clés utiles. Il faut aussi deux nouvelles `ref`, `page` et `dernierePage` :

```js
const page = ref(1);
const dernierePage = ref(1);

function chargerProduits(numero) {
  fetch(API + "/produits?page=" + numero + "&par_page=6")
    .then((response) => response.json())
    .then((data) => {
      produits.value = data.data;
      page.value = data.current_page;
      dernierePage.value = data.last_page;
    });
}
```

Remarquez les deux paramètres dans l'URL : la page voulue, et 6 produits par page (deux lignes de 3 dans notre grille). Remarquez aussi que `page` prend la valeur renvoyée par l'API et non celle demandée : c'est le serveur qui fait foi.

C'est à vous de jouer !

- Remplacez l'appel de départ `chargerProduits()` par `chargerProduits(1)`.
- Ajoutez `page`, `dernierePage` et `chargerProduits` au `return` de `setup()`.
- Sous la grille des produits, ajoutez un bouton « Précédent », le texte « Page 2 / 3 » et un bouton « Suivant ». Au clic (`@click`), chaque bouton appelle `chargerProduits` avec le bon numéro de page.
- « Précédent » est désactivé sur la première page, « Suivant » sur la dernière. Pour cela, `:disabled="condition"` : le `:` habituel, et le bouton est désactivé tant que la condition est vraie.

::: details Coup de pouce : les deux conditions

Vous êtes sur la première page quand `page === 1`, et sur la dernière quand `page === dernierePage`.

:::

::: details Voir l'une des solutions possibles

```html
<div class="pagination">
  <button class="secondary" :disabled="page === 1" @click="chargerProduits(page - 1)">Précédent</button>
  <span>Page {{ page }} / {{ dernierePage }}</span>
  <button class="secondary" :disabled="page === dernierePage" @click="chargerProduits(page + 1)">Suivant</button>
</div>
```

Et, dans le `<style>`, pour aligner le tout au centre :

```css
.pagination { display: flex; gap: 1rem; align-items: center; justify-content: center; }
```

Dans le template, `page` s'écrit sans `.value` : `chargerProduits(page + 1)` demande la page suivante.

:::

![La boutique paginée](./ressources/api_vue_pagination.png)

::: tip Point de contrôle

La boutique affiche 6 produits et « Page 1 / 3 » (selon votre nombre de produits). « Suivant » charge les 6 suivants, « Précédent » est grisé sur la première page, « Suivant » sur la dernière. Dans l'onglet **Réseau**, chaque clic envoie une requête `/api/produits?page=…&par_page=6`.

:::

::: details Question : qui grise et dégrise les boutons ?

Relisez `chargerProduits` : elle ne touche jamais aux boutons, ni au texte « Page 2 / 3 ». Elle change seulement trois données, `produits`, `page` et `dernierePage`.

C'est VueJS qui fait le reste : les cartes, le numéro de page et l'état des boutons dépendent de ces données, il les met donc tous à jour. C'est l'expérience du bouton « Vider », en plus utile.

:::

Aucune autre page n'a eu besoin d'être touchée : elles n'appellent pas `GET /api/produits`, la pagination ne les regarde pas.

N'oubliez pas de faire un commit, dans les deux projets.

```sh
# Dans api/
git add .
git commit -m "Pagination de la liste des produits"

# Dans client/
git add .
git commit -m "Pagination de la liste des produits"
```

## Une nouvelle table : les favoris

Votre boutique évolue : les clients veulent mettre des produits de côté, sans les commander tout de suite. Il faut une nouvelle table, `favoris` : un favori relie **un client** à **un produit**.

Au passage, vous allez faire évoluer la base d'un projet qui existe déjà et remettre les modèles à jour : c'est le cas le plus courant en entreprise, on ne repart jamais de zéro.

### La table

Exécutez ce script dans votre base de données, comme celui du début du TP :

```sql
CREATE TABLE favoris (
  id int(11) NOT NULL PRIMARY KEY AUTO_INCREMENT,
  id_client int(11) NOT NULL,
  id_produit int(11) NOT NULL,
  UNIQUE KEY favori_unique (id_client, id_produit),
  CONSTRAINT fk_favori_client FOREIGN KEY (id_client) REFERENCES clients (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_favori_produit FOREIGN KEY (id_produit) REFERENCES produits (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8 COLLATE=utf8_bin;
```

Les deux clés étrangères relient la table aux clients et aux produits. La ligne `UNIQUE KEY` interdit qu'un même produit soit deux fois dans les favoris d'un même client : retenez-la, elle va nous servir.

### Mettre à jour les modèles

Pour Laravel, la table `favoris` n'existe pas encore : aucun modèle ne la représente. Nous allons relancer le générateur qui a créé les modèles au début du TP, mais table par table cette fois. Son option `--table` indique **quelle table lire** : seul le modèle de cette table est écrit, les autres ne bougent pas.

Deux modèles nous intéressent :

- `Favori`, le nouveau modèle de la table `favoris` ;
- `Client`, pour qu'il connaisse ses favoris (une relation `favoris()`, comme il a déjà `commandes()`).

::: danger Avant de lancer la commande

Le générateur écrit les modèles **à partir de la base de données**. Il ne sait rien de ce que vous avez ajouté à la main, comme le `use HasApiTokens, HasFactory, Notifiable;` de `Client`. S'il réécrit un modèle existant, ces lignes disparaissent.

Faites donc un commit **avant**, côté API. Git vous montrera ensuite exactement ce que la commande a changé.

```sh
git add .
git commit -m "Avant la mise à jour des modèles"
```

:::

D'abord le nouveau modèle :

```sh
php artisan code:models --table=favoris
```

```sh
git status
```

```
Untracked files:
 app/Models/Favori.php
```

Un seul fichier, tout neuf : aucun risque. Ouvrez `Favori.php`. Il contient deux relations, `client()` et `produit()` (`belongsTo` : un favori **appartient à** un client et à un produit), et un `$fillable` avec `id_client` et `id_produit`. Le générateur a tout déduit des clés étrangères de la table.

Ensuite, le modèle `Client`, qui doit apprendre qu'il a des favoris. Pour cela, on lui fait relire la table `clients` :

```sh
php artisan code:models --table=clients
```

Cette fois, le fichier existait déjà. Regardons ce que la commande en a fait :

```sh
git diff app/Models/Client.php
```

```diff
 use Illuminate\Database\Eloquent\Collection;
-use Illuminate\Database\Eloquent\Factories\HasFactory;
 use Illuminate\Database\Eloquent\Model;
-use Illuminate\Notifications\Notifiable;
-use Laravel\Sanctum\HasApiTokens;
 …
  * @property Collection|Commande[] $commandes
+ * @property Collection|Favori[] $favoris
 …
 class Client extends Model
 {
- use HasApiTokens, HasFactory, Notifiable;
-
  protected $table = 'clients';
 …
+
+ public function favoris()
+ {
+  return $this->hasMany(Favori::class, 'id_client');
+ }
 }
```

::: details Question : que nous apprend ce `git diff` ?

- Les lignes en `+` (vertes) sont ce que le générateur a ajouté : la relation `favoris()`. Un client **a plusieurs** favoris (`hasMany`), reliés par la colonne `id_client`. En relisant la table `clients`, le générateur a vu que la table `favoris` pointait vers elle.
- Les lignes en `-` (rouges) sont ce qu'il a supprimé : vos `use` et la ligne `use HasApiTokens, HasFactory, Notifiable;`. Ils n'existent pas dans la base de données, le générateur ne pouvait pas les connaître.

Sans le commit, vous auriez perdu ces lignes sans vous en rendre compte… jusqu'au prochain `db:seed`, qui aurait échoué.

:::

C'est à vous : remettez dans `Client.php` les lignes supprimées. Les lignes rouges du `diff` sont exactement celles à recopier.

::: tip Point de contrôle

- `git status` montre `Favori.php` (nouveau) et `Client.php` (modifié), et **rien d'autre** : `Produit`, `Commande` n'ont pas bougé.
- `git diff app/Models/Client.php` ne montre plus **aucune** ligne en `-` : seulement les ajouts du générateur (la relation `favoris()`).

:::

Et `Produit` ? La table `favoris` pointe aussi vers `produits` : `php artisan code:models --table=produits` lui ajouterait une relation `favoris()` (« les clients qui ont ce produit en favori »)… et effacerait son `use HasFactory;`. Nous n'en avons pas besoin dans ce TP, nous ne le touchons pas.

::: details Et `php artisan code:models` tout court ?

Sans `--table`, le générateur réécrit **tous** les modèles d'un coup : `Favori` est créé, `Client` et `Produit` reçoivent leur relation `favoris()`… et perdent tous les deux ce que vous y aviez ajouté. Ça fonctionne aussi, à condition d'avoir fait un commit avant et de tout vérifier avec `git diff`. Avec `--table`, vous savez exactement quels fichiers vont changer.

:::

### Les routes des favoris

Côté API, trois routes, sur le modèle des commandes :

| Méthode  | Chemin                    | Fonctionnalité                                                     |
| -------- | ------------------------- | ------------------------------------------------------------------ |
| `POST`   | `/api/favoris`            | Ajouter un produit aux favoris d'un client (`idClient`, `idProduit` dans le corps) |
| `GET`    | `/api/favoris/{idClient}` | Les favoris d'un client, chacun avec son produit                   |
| `DELETE` | `/api/favoris/{idFavori}` | Retirer un favori                                                  |

C'est à vous de jouer ! Créez un contrôleur `FavorisController` avec trois méthodes, `ajouter`, `favorisClient` et `supprimer`, puis déclarez les trois routes dans `routes/api.php`. Testez chacune dans Postman.

::: details Besoin d'aide pour `favorisClient` ?

C'est le moment d'utiliser la relation que le générateur vient d'ajouter : on part du client, on demande ses favoris, et on embarque le produit de chacun avec `with('produit')`, comme pour les commandes.

```php
Client::find($idClient)->favoris()->with('produit')->get()
```

:::

::: details Voir l'une des solutions possibles

```php
<?php

namespace App\Http\Controllers;

use App\Models\Client;
use App\Models\Favori;
use Illuminate\Http\Request;

class FavorisController extends Controller
{
    function ajouter(Request $request){
        $favori = new Favori();
        $favori->id_client = $request->idClient;
        $favori->id_produit = $request->idProduit;
        $favori->save();

        return response()->json($favori);
    }

    function favorisClient($idClient){
        return response()->json(Client::find($idClient)->favoris()->with('produit')->get());
    }

    function supprimer($idFavori){
        Favori::destroy($idFavori);

        return response()->json(["message" => "Favori supprimé"]);
    }
}
```

Et dans `routes/api.php` :

```php
Route::post('/favoris', [FavorisController::class, "ajouter"]);
Route::get('/favoris/{idClient}', [FavorisController::class, "favorisClient"]);
Route::delete('/favoris/{idFavori}', [FavorisController::class, "supprimer"]);
```

:::

Vos routes fonctionnent ? Mettons-les à l'épreuve, avec deux cas que l'on oublie souvent.

**Premier cas : le même favori deux fois.** Envoyez deux fois de suite le même `POST /api/favoris` (même client, même produit). La seconde fois :

```
HTTP/1.1 500 Internal Server Error
SQLSTATE[23000]: Integrity constraint violation: 1062 Duplicate entry '1-3' for key 'favori_unique'
```

C'est la `UNIQUE KEY` de la table : la base de données refuse le doublon, et Laravel transforme ce refus en erreur 500. La base est protégée, mais une erreur 500 pour un client qui clique deux fois sur « Ajouter aux favoris », ce n'est pas très accueillant.

Eloquent a une méthode faite pour ça : `firstOrCreate([...])` cherche une ligne qui correspond aux valeurs données, et ne la crée que si elle n'existe pas. Dans les deux cas, elle renvoie le favori. À vous de l'utiliser dans `ajouter`.

::: details Voir l'une des solutions possibles

```php
function ajouter(Request $request){
    $favori = Favori::firstOrCreate([
        'id_client' => $request->idClient,
        'id_produit' => $request->idProduit,
    ]);

    return response()->json($favori);
}
```

`firstOrCreate` remplit le modèle avec le tableau donné : elle a besoin que `id_client` et `id_produit` soient dans le `$fillable` du modèle. C'est le cas, le générateur l'a écrit pour vous.

:::

**Second cas : un client qui n'existe pas.** Appelez `GET /api/favoris/99` :

```
HTTP/1.1 500 Internal Server Error
Call to a member function favoris() on null
```

`Client::find(99)` ne trouve personne et renvoie `null`, sur lequel on appelle `favoris()`. Remplacez `find` par `findOrFail` : si le client n'existe pas, Laravel s'arrête et répond lui-même une `404`.

```
HTTP/1.1 404 Not Found
{"message":"No query results for model [App\\Models\\Client] 99"}
```

::: tip Point de contrôle

- `POST /api/favoris` renvoie le favori, avec son `id`. Le même envoi une seconde fois renvoie le même favori, sans erreur.
- `GET /api/favoris/1` renvoie les favoris du client 1, chacun avec un objet `produit`.
- `GET /api/favoris/99` renvoie une `404`.
- `DELETE /api/favoris/{idFavori}` retire le favori : il disparaît de la liste.

:::

### Les favoris dans la boutique

Dernière étape, la boutique. Cette fois je vous donne le cahier des charges et quelques pistes : vous avez déjà écrit tout ce qu'il faut pour les commandes.

**Sur `produit.html`**, un bouton « Ajouter aux favoris », à côté de « Commander » :

- Une fonction `ajouterFavori`, sur le modèle de `commander` : un `POST` vers `API + "/favoris"` avec le client (`lireIdClient()`) et le produit.
- Un message de confirmation : vous pouvez réutiliser la `ref` `message`.

**Sur `commandes.html`**, une section « Mes favoris », sous le tableau des commandes :

- Une `ref` `favoris` et une fonction `chargerFavoris`, appelée à l'ouverture de la page **et** quand le numéro de client change.
- Un tableau avec, pour chaque favori, le nom du produit (en lien vers sa page `produit.html?id=…`), son prix TTC et un bouton « Retirer ».
- Une fonction `supprimerFavori(id)`, qui recharge les favoris une fois la suppression faite.
- Un message « Aucun favori pour ce client. » quand la liste est vide.

![Les favoris sur la page Mes commandes](./ressources/api_vue_favoris.png)

::: details Besoin d'aide ?

- Le nom du produit est dans `favori.produit.nom`, grâce au `with('produit')` de votre route. Même chose pour son prix : `prixTTC(favori.produit)`.
- `prixTTC` doit être importée de `commun.js` dans `commandes.html`, puis ajoutée au `return`.
- `changerClient` recharge déjà les commandes : ajoutez-y l'appel à `chargerFavoris()`.
- Le bouton n'apparaît pas, ou la console parle de `not defined on instance` ? Une fonction ou une `ref` manque dans le `return`.

:::

::: details Voir l'une des solutions possibles

Dans `produit.html`, le bouton (dans le `<footer>`, après « Commander ») :

```html
<button class="outline" @click="ajouterFavori">Ajouter aux favoris</button>
```

Et la fonction, à ajouter au `return` :

```js
function ajouterFavori() {
  fetch(API + "/favoris", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ idClient: lireIdClient(), idProduit: produit.value.id }),
  })
    .then((response) => response.json())
    .then(() => (message.value = produit.value.nom + " est dans vos favoris ⭐"));
}

return { produit, message, prixTTC, commander, ajouterFavori };
```

Dans `commandes.html`, la section, après le tableau des commandes :

```html
<h2>Mes favoris</h2>
<p v-if="favoris.length === 0">Aucun favori pour ce client.</p>
<table v-else>
  <tr v-for="favori in favoris" :key="favori.id">
    <td><a :href="'produit.html?id=' + favori.produit.id">{{ favori.produit.nom }}</a></td>
    <td>{{ prixTTC(favori.produit) }} € TTC</td>
    <td><button class="outline" @click="supprimerFavori(favori.id)">Retirer</button></td>
  </tr>
</table>
```

Et le script :

```js
import { API, prixTTC, lireIdClient, enregistrerIdClient } from "./commun.js";

// dans setup()
const favoris = ref([]);

function chargerFavoris() {
  fetch(API + "/favoris/" + idClient.value)
    .then((response) => response.json())
    .then((data) => (favoris.value = data));
}

function changerClient() {
  enregistrerIdClient(idClient.value);
  chargerCommandes();
  chargerFavoris();
}

function supprimerFavori(id) {
  fetch(API + "/favoris/" + id, { method: "DELETE", headers: { Accept: "application/json" } })
    .then(() => chargerFavoris());
}

chargerCommandes();
chargerFavoris();

return { idClient, commandes, favoris, prixTTC, changerClient, supprimerCommande, supprimerFavori };
```

:::

Votre page fonctionne ? Saisissez le client `99` dans « Numéro de client », console ouverte.

::: details Question : pourquoi la page plante-t-elle avec le client 99 ?

La console affiche `TypeError: Cannot read properties of undefined (reading 'id')`, et les favoris du client précédent restent affichés.

Votre route répond maintenant `404` pour un client inconnu, avec un objet JSON `{"message": "No query results…"}`. Or `chargerFavoris` range la réponse dans `favoris` sans regarder le code de retour : `favoris` contient un objet au lieu d'une liste, le `v-for` parcourt ses valeurs (le texte du message), et `favori.produit.id` plante. L'affichage s'arrête là, d'où les anciens favoris encore à l'écran.

`fetch` ne considère pas une `404` comme une erreur : c'est à vous de regarder la réponse. `response.ok` vaut `true` pour un code `200` à `299`, `false` sinon :

```js
fetch(API + "/favoris/" + idClient.value)
  .then((response) => (response.ok ? response.json() : []))
  .then((data) => (favoris.value = data));
```

Si la réponse n'est pas bonne, on range une liste vide : « Aucun favori pour ce client. »

:::

::: tip Point de contrôle

- Sur la page d'un produit, « Ajouter aux favoris » affiche le message. Un second clic ne provoque pas d'erreur.
- « Mes commandes » liste les favoris sous les commandes, avec leur prix TTC. Le nom mène à la page du produit, « Retirer » le fait disparaître.
- En changeant de client, les commandes **et** les favoris changent. Avec le client `99`, la page affiche « Aucun favori pour ce client. », sans erreur dans la console.

:::

Un dernier commit, dans les deux projets.

```sh
# Dans api/
git add .
git commit -m "Table des favoris : modèle et routes"

# Dans client/
git add .
git commit -m "Favoris sur la page produit et la page Mes commandes"
```

## Aller plus loin : sécuriser l'API avec Sanctum

Pour aller plus loin dans la partie API, vous pouvez :

- Utiliser `sanctum` pour créer des tokens d'authentification. <<https://laravel.com/docs/11.x/sanctum>
- Utilisez-les `abilities` pour gérer les droits d'accès. <https://laravel.com/docs/11.x/sanctum#token-abilities>

Sanctum, c'est un package (un peu comme Breeze), mais ici pas d'interface, nous avons « juste » la logique pour :

- Créer des tokens d'authentification (`$token = $request->user()->createToken('nom-du-token');`)
- Gérer les droits d'accès pour chaque route (`->middleware('auth:sanctum')`)
- Authentifier les utilisateurs via un token (appelé bearer token).

![Le parcours d'un token Sanctum](./ressources/api_sanctum_token.svg)

::: tip C'est du bonus

Cette partie n'intéressera pas tout le monde. Si vous êtes intéressé, vous pouvez regarder la documentation de Sanctum. Et me demander si vous avez des questions.

:::

::: warning Avant de copier le code : trois réglages

Ce code suppose que le modèle authentifié est `User`. Pour l'utiliser avec votre modèle `Client` :

1. `Client` doit hériter de `Illuminate\Foundation\Auth\User` (comme dans [le TP Comprendre l'authentification](./authentification_manuelle.md)) et utiliser `HasApiTokens`.
2. Dans `config/auth.php`, faites pointer le provider sur `App\Models\Client::class`, sinon `auth()->attempt()` cherche dans la table `users`.
3. Depuis Laravel 11, les middlewares `abilities` et `ability` ne sont plus enregistrés d'office. Ajoutez-les dans `bootstrap/app.php` :

```php
->withMiddleware(function (Middleware $middleware) {
    $middleware->alias([
        'abilities' => \Laravel\Sanctum\Http\Middleware\CheckAbilities::class,
        'ability' => \Laravel\Sanctum\Http\Middleware\CheckForAnyAbility::class,
    ]);
})
```

:::

Exemple de code complet :

Méthode login pour authentifier un client en mode API (méthode à ajouter dans le contrôleur de votre choix) :

```php
public function login(Request $request)
    {
        // Validation des données, email et mot de passe sont obligatoires et l'email doit être un email
        $request->validate([
            'email' => 'required|email',
            'password' => 'required',
        ]);

        // Authentification du user, `attempt` permet de vérifier les identifiants du user
        // Si ils sont incorrects, une erreur 401 est retournée (Unauthorized)
        if (!auth()->attempt($request->only('email', 'password'))) {
            return response([
                'message' => 'Invalid credentials',
            ], 401);
        }

        // Récupération du user authentifié (avec le auth()->attempt, le user est authentifié)
        $user = auth()->user();

        // Création d'un token pour le user (sanctum, le token sera stocké en base de données et sera utilisé pour authentifier le user dans les prochaines requêtes)
        // via un Bearer Token
        $token = $user->createToken('token-name')->plainTextToken;

        // Retourne une réponse JSON avec le user et le token
        return response([
            'user' => $user,
            'token' => $token,
        ]);
    }
```

Méthode logout pour déconnecter un user :

```php
public function logout(Request $request)
    {
        $request->user()->currentAccessToken()->delete();

        return response([
            'message' => 'Logged out',
        ]);
    }
```

Exemple d'appel via CURL, création d'un token :

```sh
curl -X POST http://localhost:8000/api/login \
     -H "Content-Type: application/json" \
     -d '{
           "email": "valentin@demo.fr",
           "password": "password"
         }'
```

Ici, `email` et `password` sont l'équivalent des champs d'un formulaire de connexion. Vous devez les remplacer par les valeurs présentes dans votre base de données.

Validation du token :

```sh
curl -X GET http://localhost:8000/api/user -H "Authorization: Bearer TOKEN-OBTENU-PRECÉDEMMENT"
```

Ce que vous devez observer : avec le token, `200` et les données du client ; sans token (ou avec un token révoqué par `logout`), `401` :

```
HTTP/1.1 401 Unauthorized
{"message":"Unauthenticated."}
```

### À faire

- Ajouter une route permettant de lister les produits. Cette route doit être accessible uniquement aux utilisateurs authentifiés.
- Créer un token de type admin (abilities : `admin`), qui permettra d'accéder à une route permettant de lister les commandes de tous les clients.

Pour créer un token avec des abilities, il suffit de passer un tableau associatif en paramètre de la méthode `createToken()`. Exemple :

```php
$token = $request->user()->createToken('token-name', ['admin'])->plainTextToken;
```

::: warning Piège

Un token créé sans liste d'abilities (`createToken('token-name')`) possède l'ability `*` : il passe **tous** les contrôles, y compris `abilities:admin`. Pour que la démonstration ait un sens, donnez une ability explicite aux tokens ordinaires (`['client']` par exemple). Un token sans la bonne ability doit obtenir :

```
HTTP/1.1 403 Forbidden
{"message":"Invalid ability provided."}
```

:::

Puis dans le middleware, vous pouvez vérifier les abilities de l'utilisateur. Exemple :

```php
Route::get('/commandes', [CommandesController::class, "liste"])->middleware('auth:sanctum', 'abilities:admin');
```

## Conclusion

Nous avons maintenant terminé la partie API. Nous avons vu comment créer des routes, des contrôleurs et des modèles. Nous avons aussi vu comment utiliser les méthodes `get()`, `post()`, `put()` et `delete()` pour créer des routes.

En Bonus, nous avons aussi vu comment utiliser les méthodes `where()` et `with()` pour filtrer les résultats, et `paginate()` pour découper une liste en pages (en validant les paramètres reçus). Nous avons fait évoluer la base avec la table `favoris`, et mis à jour seulement les modèles concernés avec `code:models --table=…` (en vérifiant avec `git diff` ce que la commande avait changé). Nous avons également vu comment il était possible de sécuriser nos routes avec Laravel Sanctum.

Avec la boutique vous avez également écrit votre premier client : un projet à part, une interface VueJS avec une page par écran, qui ne connaît de votre application que l'adresse de son API, ses routes et son JSON. Comme il vit sur une autre origine, vous avez croisé CORS, que vous retrouverez avec tous les clients web. Une application mobile pourra demain consommer exactement les mêmes routes.

Côté client, la suite :

- VueJS pour le web : [créer une application Web complète avec VueJS 3](/tp/vuejs3/application.md) (Vite, composants, routeur). Le menu recopié dans chaque page y devient un composant, écrit une seule fois.
- Flutter pour le mobile.

Vous avez un exemple d'application [Flutter utilisant une API](/tp/flutter/sample_code.md). Vous pouvez vous en inspirer pour réaliser votre application.

<iframe src="https://giphy.com/embed/m9eG1qVjvN56H0MXt8" width="295" height="480" frameBorder="0" class="giphy-embed" allowFullScreen></iframe>
