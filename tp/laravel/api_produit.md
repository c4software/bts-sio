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

Pour que cette API serve à quelque chose, nous allons aussi écrire un client : une petite boutique en VueJS, que nous compléterons à chaque nouvelle route. Voici la page terminée :

![La boutique VueJS, la liste des produits](./ressources/api_vue_liste.png)

## Prérequis

Pour pouvoir réaliser ce TP, vous devez avoir installé Composer sur votre machine. Je vous invite à suivre la documentation officielle : [https://getcomposer.org/download/](https://getcomposer.org/download/) si ce n'est pas déjà fait.

## La base de données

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

## Création d'un projet

Maintenant que nous avons notre base de données, nous allons créer notre projet. Pour cela, nous allons utiliser la commande `create-project` de Composer.

✋ Attention, le projet sera créé dans le dossier courant.

```bash
composer create-project --prefer-dist laravel/laravel mon-premier-projet
```

La commande va télécharger l'ensemble des dépendances nécessaire et va créer un dossier `mon-premier-projet` avec les sources.

::: details vous avez récupéré le projet via GIT ?

Si vous avez récupéré le projet depuis GIT vous n'allez bien évidemment pas utiliser la commande `create-project`… Par contre vous allez devoir réinstaller les dépendances (`vendor`) de votre projet. C'est très simple :

Dans le dossier de votre projet, lancer la commande :

```sh
composer install
```

:::

## Initialisation

Votre nouveau projet contient un fichier `.env` ouvrez-le, et indiquer à Laravel la base de données à utiliser.

## Tester le projet

Avant de commencer à coder, nous allons tester que notre projet fonctionne correctement. Pour cela, nous allons utiliser la commande `serve` de Laravel.

```bash
php artisan serve
```

## Activer les API

Depuis Laravel 11, la partie API n'est plus activée par défaut. Pour activer la partie API, il suffit de réaliser la commande suivante :

```sh
php artisan install:api
```

## Importer la base de données

L'idée de ce TP est de générer automatiquement les modèles à partir de la structure de votre base de données.

Pourquoi générer nos modèles ? L'avantage de générer nos modèles c'est qu'ils vont vraiment être complets.

Ils contiendront évidemment les, `$fillable` mais également les jointures entre les tables !

### Installer le générateur de modèle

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

### Générer les modèles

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

### Les modèles générés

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

## Créer un jeu de données de test

Nous avons donc maintenant une base de données de test. Avant d'aller plus loin… Je vous laisse insérer des données fictives pour que nous ayons un peu de contenu.

Vous avez deux façons de faire ça :

- Directement en base « manuellement ».
- [Via Une Factories + Un Seeder de Laravel](https://laravel.com/docs/8.x/seeding)

L'avantage du seeder ? Il va permettre de créer beaucoup de données en un rien de temps ! 50 Clients ? Aucun problème !

### Autoriser les factories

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

### Créer une factory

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

### Définir votre Seeder

Éditer maintenant le DatabaseSeeder pour ajouter dans le run() :

```php
Client::factory()->count(50)->create();
```

```shell
php artisan db:seed
# Vous avez maintenant 50 clients dans votre table
```

### Et les Produits ?

C'est à vous que je vous laisse réaliser la même opération pour les produits.

::: tip Aide
pour l'image du produit, vous pouvez utiliser [https://picsum.photos/200/300](https://picsum.photos/200/300) pour générer des images aléatoires.
:::

## Création de l'API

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

## Testons les modèles

Vous avez maintenant à votre disposition l'ensemble des modèles de votre base de données.

Les modèles seuls ne sont pas très utiles. Nous allons donc déclarer un contrôleur qui va nous permettre de les requêter.

### 1. Création du contrôleur

```sh
php artisan make:controller ProduitsController
```

### 2. Déclarer les routes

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

### 3. Déclarer la méthode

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

### 4. Testons

Pour tester, il suffit de lancer votre serveur et d'aller sur la route `/api/produits`. 

Pour tester, nous avons deux cas, soit vous avez un navigateur, soit vous avez un outil de requête HTTP.

#### Avec un navigateur

Si vous avez un navigateur, vous pouvez aller sur la route `/api/produits` et vous devriez voir un tableau JSON (Chrome propose une case « Pretty-print » pour le rendre lisible) :

![La liste des produits en JSON dans le navigateur](./ressources/api_produits_navigateur.png)

#### Avec un outil de requête HTTP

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

## La boutique VueJS : afficher les produits

Votre première route fonctionne, mais elle ne parle pour l'instant qu'à Postman. Un client, lui, doit afficher les produits avec leur image. Nous allons donc démarrer la boutique : elle communiquera avec votre projet Laravel uniquement par l'API, et nous l'enrichirons à chaque nouvelle route.

La boutique va récupérer les produits **en Ajax** : la page se charge, puis le JavaScript demande les données à l'API avec `fetch` et les affiche. C'est ce que vous avez pratiqué dans le TP [Pratiquer l'Ajax](/tp/javascript/tp4.md), dans sa partie « Le serveur génère juste la donnée (au format JSON) ». Ici il n'y a plus du tout de Blade : la page est construite par le JavaScript, qui ne fait qu'afficher le JSON de l'API. Une application mobile s'y prendrait de la même façon.

::: details L'Ajax et les promesses, un rappel

L'Ajax, c'est charger du contenu **après** le chargement de la page, sans la recharger. C'est grâce à lui que Gmail affiche vos nouveaux mails ou qu'un chat se met à jour tout seul.

Le mot important est **asynchrone**. Jusqu'ici, quand vous écriviez une ligne de code, son résultat était disponible à la ligne suivante. Avec l'Ajax, ce n'est plus vrai : la demande part à la ligne 1, mais la réponse arrive « plus tard » (le réseau, le serveur, la base de données prennent du temps). Combien de temps ? Vous ne le savez pas.

C'est pour cela que `fetch` ne renvoie pas la réponse, mais une **promesse** (_Promise_) : « je vous donnerai la réponse quand elle sera là ». Avec `.then(...)`, vous donnez la fonction à exécuter **à ce moment-là**. Ce n'est pas vous qui l'appelez, c'est le navigateur, quand la réponse arrive.

```js
fetch("/api/produits")                       // 1. part tout de suite, renvoie une promesse
  .then((response) => response.json())       // 3. la réponse est là : on lit son JSON (encore une promesse)
  .then((data) => (produits.value = data));  // 4. le JSON est lu : on le range dans la page

console.log("Je m'affiche AVANT les produits"); // 2. exécuté sans attendre la réponse
```

![fetch et ses promesses](./ressources/api_vue_promesse.svg)

Le piège classique, au début : écrire du code juste après le `fetch` en pensant que les données sont déjà là. Elles ne le sont pas encore : tout ce qui a besoin de la réponse doit être **dans** un `.then`.

:::

Pour rester simple, la boutique tiendra dans un seul fichier, `public/boutique.html`. Pas de `npm`, pas de Vite, pas de second projet à lancer. Laravel sert le contenu de `public/` tel quel, votre page sera donc sur le même serveur que l'API. Pour le style, nous utilisons [Pico CSS](https://picocss.com/) : une balise `<link>` et vos balises HTML sont présentables sans écrire de CSS.

### La page de départ

Créez le fichier `public/boutique.html` avec le contenu suivant :

```html
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
    <style>
      .produits { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 1rem; }
    </style>
  </head>
  <body>
    <main class="container" id="app">
      <h1>Ma boutique</h1>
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

- `import` charge VueJS depuis le CDN. C'est la syntaxe des modules JavaScript, d'où le `type="module"` sur la balise `<script>`.
- `setup()` est exécutée une seule fois, au démarrage de l'application.
- `ref([])` crée une variable **réactive** (ici une liste de produits vide) : quand elle change, VueJS met la page à jour tout seul.
- Le `return` décide de ce que le template (le HTML dans `#app`) a le droit d'utiliser.
- `mount("#app")` relie l'application à la balise `<main id="app">`.

La règle `.produits` servira à afficher les produits en grille.

::: tip Point de contrôle

Votre serveur Laravel tourne (`php artisan serve`) ? Ouvrez `http://localhost:8000/boutique.html` : le titre « Ma boutique » s'affiche, et la console du navigateur (<kbd>F12</kbd>) montre `Ding ! 🍪 Votre code fonctionne !`.

:::

### Afficher les produits

Première utilisation de notre API : la route `GET /api/produits`. Dans `setup()`, on ajoute une fonction `chargerProduits` et on l'appelle tout de suite :

```js
setup() {
  const produits = ref([]);

  function chargerProduits() {
    fetch("/api/produits")
      .then((response) => response.json())
      .then((data) => (produits.value = data));
  }

  console.log("Ding ! 🍪 Votre code fonctionne !");
  chargerProduits();

  return { produits };
},
```

Le JSON renvoyé par `ProduitsController::liste()` arrive dans `produits.value`. Pour lire ou changer le contenu d'une `ref` depuis `setup()`, on passe toujours par `.value` (dans le template, en revanche, on écrit simplement `produits`). Il ne reste qu'à afficher la liste avec un `v-for`, sous le titre :

```html
<div class="produits">
  <article v-for="produit in produits" :key="produit.id">
    <img :src="produit.lien_image" :alt="produit.nom" />
    <h3>{{ produit.nom }}</h3>
    <p>{{ produit.prix }} € HT</p>
  </article>
</div>
```

Les noms utilisés (`nom`, `lien_image`, `prix`) sont ceux des colonnes de votre table `produits` : c'est le JSON de l'API qui décide de ce que vous pouvez afficher.

::: details Question : pourquoi `/api/produits` et pas `http://localhost:8000/api/produits` ?

Parce que la page et l'API sont sur le même serveur. Une adresse qui commence par `/` est complétée par le navigateur avec le serveur de la page. Autre avantage : si vous déployez demain sur `https://ma-boutique.fr`, vous n'avez rien à changer.

Si votre page était ailleurs (un fichier ouvert en double-cliquant, un projet Vite sur le port `5173`), le navigateur appliquerait la règle **CORS** (_Cross-Origin Resource Sharing_, partage entre origines différentes) : c'est alors au serveur de dire « j'accepte les requêtes venant de cette origine », dans `config/cors.php` côté Laravel. En restant dans `public/`, la question ne se pose pas.

:::

Rechargez la page.

::: tip Point de contrôle

La page affiche vos produits avec leur image. Dans l'onglet **Réseau** des outils de développement, la requête vers `/api/produits` passe avec sa réponse JSON : c'est la même que dans Postman.

:::

### Le prix TTC

Votre API renvoie un prix HT et un taux de TVA. Le prix TTC, c'est un calcul, donc il se fait en JavaScript, dans une fonction appelée depuis le template.

C'est à vous de jouer ! Écrivez une fonction `prixTTC(produit)` qui retourne le prix TTC avec deux décimales, puis affichez <code v-pre>{{ prixTTC(produit) }} € TTC</code> à la place du prix HT.

::: details Voir l'une des solutions possibles

```js
function prixTTC(produit) {
  return (produit.prix * (1 + produit.tva / 100)).toFixed(2);
}

// et on l'ajoute au return
return { produits, prixTTC };
```

`toFixed(2)` arrondit à deux décimales. Elle transforme aussi le nombre en texte, ce qui convient très bien à l'affichage.

:::

## Point étape : GIT

Et Git ? Vous avez oublié de faire un commit ? Pas de panique, vous pouvez toujours faire un commit avec les fichiers modifiés.

```sh
git add .
git commit -m "Ajout de la liste des produits (API et boutique VueJS)"
```

## La route permettant de récupérer un produit en particulier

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

### Le détail dans la boutique

Votre route `GET /api/produits/{id}` fonctionne ? Utilisons-la dans `boutique.html` : au clic sur un bouton « Voir », la page demande le produit à l'API et l'affiche en grand au-dessus de la liste.

Dans `setup()`, ajoutez une `ref` `produitSelectionne` initialisée à `null`, puis la fonction qui va la remplir. Les deux doivent finir dans le `return` :

```js
const produitSelectionne = ref(null);

function voirProduit(id) {
  fetch("/api/produits/" + id)
    .then((response) => response.json())
    .then((data) => (produitSelectionne.value = data));
}

return { produits, produitSelectionne, prixTTC, voirProduit };
```

Puis, dans chaque carte, le bouton qui l'appelle :

```html
<button @click="voirProduit(produit.id)">Voir</button>
```

Je vous laisse écrire la partie affichage, au-dessus de la grille des produits :

- Un bloc `<article>` affiché seulement si `produitSelectionne` n'est pas vide (`v-if`).
- Le nom, l'image, la description, le prix HT et le prix TTC du produit sélectionné.
- Un bouton « Fermer » qui remet `produitSelectionne` à `null`. Dans le template on écrit sans `.value`, VueJS s'en occupe.

::: details Voir l'une des solutions possibles

```html
<article v-if="produitSelectionne">
  <header>{{ produitSelectionne.nom }}</header>
  <img :src="produitSelectionne.lien_image" :alt="produitSelectionne.nom" />
  <p>{{ produitSelectionne.description }}</p>
  <p>{{ produitSelectionne.prix }} € HT, soit <strong>{{ prixTTC(produitSelectionne) }} € TTC</strong></p>
  <footer>
    <button class="secondary" @click="produitSelectionne = null">Fermer</button>
  </footer>
</article>
```

:::

![Le détail d'un produit](./ressources/api_vue_detail.png)

::: details Question : nous avions déjà le produit dans la liste, pourquoi rappeler l'API ?

La remarque est juste, ici ce serait possible. Mais dans une vraie application la liste ne contient souvent qu'un résumé (nom, prix, vignette), et la route de détail renvoie bien plus d'informations (avis, stock, photos…). Profitez-en pour utiliser votre deuxième route.

:::

N'oubliez pas de faire un commit si tout fonctionne.

## Créer un nouveau produit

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

### Le formulaire d'ajout dans la boutique

Jusqu'ici nous n'avons fait que lire (`GET`). Créer un produit demande d'envoyer des données : `POST /api/produits` avec un corps en JSON, comme dans Postman. Avec `fetch` cela se passe dans un second paramètre :

```js
fetch("/api/produits", {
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

C'est à vous ! En reprenant [les formulaires et `v-model` vus en prise en main](/tp/vuejs3/tp0.md) :

- Ajoutez dans `setup()` une `ref` `nouveauProduit` contenant un objet avec les champs `nom`, `description`, `lien_image`, `prix` et `tva`.
- Sous la liste, créez un formulaire `<form @submit.prevent="ajouterProduit">` avec un champ par propriété (`v-model`).
- Écrivez la fonction `ajouterProduit` : l'appel `fetch` ci-dessus, puis, dans le `.then`, ajoutez le produit renvoyé par l'API à la liste (`produits.value.push(...)`) et videz le formulaire.
- Ajoutez le tout au `return` de `setup()`.

::: details Besoin d'aide pour le formulaire ?

`v-model.number` convertit la saisie en nombre, sinon le prix part comme du texte. Pour l'image, une valeur par défaut `https://picsum.photos/300/200` évite de chercher une URL à chaque test.

```html
<h2>Ajouter un produit</h2>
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
```

:::

::: details Voir l'une des solutions possibles

```js
const nouveauProduit = ref(produitVide());

// Un formulaire vide, utilisé au départ et après chaque ajout
function produitVide() {
  return { nom: "", description: "", lien_image: "https://picsum.photos/300/200", prix: null, tva: 20 };
}

function ajouterProduit() {
  fetch("/api/produits", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(nouveauProduit.value),
  })
    .then((response) => response.json())
    .then((data) => {
      produits.value.push(data);
      nouveauProduit.value = produitVide();
    });
}

return { produits, produitSelectionne, nouveauProduit, prixTTC, voirProduit, ajouterProduit };
```

Appeler `produitVide()` avant sa déclaration n'est pas un problème : une fonction déclarée avec `function` est visible partout dans son bloc.

Pourquoi ajouter `data` (la réponse) et pas `nouveauProduit.value` ? La réponse de l'API contient l'`id` attribué par la base. Sans lui, le bouton « Voir » du nouveau produit ne fonctionnerait pas.

:::

Testez depuis votre page.

::: tip Point de contrôle

Ajoutez un produit depuis la page : il apparaît dans la grille sans rechargement. Rechargez la page : il est toujours là, donc bien en base de données.

:::

## Point étape : GIT

Et oui encore un commit…

```sh
git add .
git commit -m "Ajout de la route création d'un produit"
```

::: tip pourquoi est-ce important ?
En cas de problème, vous pourrez revenir à un commit précédent et ainsi retrouver votre code.
:::

## Créer une nouvelle commande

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

## Lister toutes les commandes d'un client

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

### Obtenir les commandes d'un client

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

### Obtenir les produits commandés par un client solution alternative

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

## Supprimer une commande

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

## La boutique : commander et suivre ses commandes

Vous avez maintenant les trois routes des commandes. Retour à la boutique : cette fois je vous guide beaucoup moins, vous avez tout ce qu'il faut. Il reste à utiliser `POST /api/commandes`, `GET /api/commandes/{idClient}` et `DELETE /api/commandes/{idCommande}`.

La page n'a pas encore de connexion. Le client est choisi par un champ « Numéro de client », une `ref` `idClient` initialisée à `1`.

Je vous laisse :

- Ajouter un bouton « Commander » dans le détail d'un produit. Il envoie une commande (quantité `1`) pour le client `idClient`, puis affiche un message de confirmation.
- Ajouter une section « Mes commandes » qui liste les commandes du client (nom du produit et quantité). Elle se charge à l'ouverture de la page, quand le numéro de client change (`@change`) et après chaque commande.
- Ajouter un bouton « Supprimer » sur chaque commande.

![Les commandes du client](./ressources/api_vue_commandes.png)

::: details Besoin d'aide pour les commandes ?

- Le corps envoyé doit reprendre les noms que lit votre contrôleur : si votre `ajouterCommande` utilise `$request->idClient` et `$request->idProduit`, envoyez `{ idClient: ..., idProduit: ..., quantite: 1 }`.
- Pour afficher le nom du produit d'une commande, votre route doit renvoyer les commandes avec leur produit, c'est le `with('produit')` vu plus haut. Vous accéderez alors au nom par `commande.produit.nom`.
- Pour supprimer : `fetch("/api/commandes/" + id, { method: "DELETE" })`, puis rechargez la liste des commandes.
- Une fonction `chargerCommandes()` appelée à trois endroits vaut mieux que trois copies du même `fetch`.
- Deux pièges classiques : dans `setup()` on écrit `idClient.value` alors que le template se contente de `idClient` ; et une fonction appelée par le template (`@click`, `@change`) doit figurer dans le `return` pour exister.

:::

Votre page fonctionne ? Comparez-la avec la version complète ci-dessous. La vôtre peut être écrite autrement, elle n'en sera pas moins juste.

::: details Voir le fichier boutique.html complet

```html
<!DOCTYPE html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Ma boutique</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
    <style>
      .produits { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 1rem; }
    </style>
  </head>
  <body>
    <main class="container" id="app">
      <h1>Ma boutique</h1>

      <article v-if="produitSelectionne">
        <header>{{ produitSelectionne.nom }}</header>
        <img :src="produitSelectionne.lien_image" :alt="produitSelectionne.nom" />
        <p>{{ produitSelectionne.description }}</p>
        <p>{{ produitSelectionne.prix }} € HT, soit <strong>{{ prixTTC(produitSelectionne) }} € TTC</strong></p>
        <footer>
          <button @click="commander(produitSelectionne)">Commander</button>
          <button class="secondary" @click="produitSelectionne = null">Fermer</button>
        </footer>
      </article>

      <div class="produits">
        <article v-for="produit in produits" :key="produit.id">
          <img :src="produit.lien_image" :alt="produit.nom" />
          <h3>{{ produit.nom }}</h3>
          <p>{{ prixTTC(produit) }} € TTC</p>
          <button @click="voirProduit(produit.id)">Voir</button>
        </article>
      </div>

      <h2>Ajouter un produit</h2>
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

      <h2>Mes commandes</h2>
      <label>
        Numéro de client
        <input v-model.number="idClient" type="number" min="1" @change="chargerCommandes" />
      </label>
      <p v-if="message">{{ message }}</p>
      <table>
        <tr v-for="commande in commandes" :key="commande.id">
          <td>{{ commande.produit.nom }}</td>
          <td>x {{ commande.quantite }}</td>
          <td><button class="outline" @click="supprimerCommande(commande.id)">Supprimer</button></td>
        </tr>
      </table>
    </main>

    <script type="module">
      import { createApp, ref } from "https://unpkg.com/vue@3/dist/vue.esm-browser.js";

      createApp({
        setup() {
          const produits = ref([]);
          const produitSelectionne = ref(null);
          const nouveauProduit = ref(produitVide());
          const idClient = ref(1);
          const commandes = ref([]);
          const message = ref("");

          function chargerProduits() {
            fetch("/api/produits")
              .then((response) => response.json())
              .then((data) => (produits.value = data));
          }

          function prixTTC(produit) {
            return (produit.prix * (1 + produit.tva / 100)).toFixed(2);
          }

          function voirProduit(id) {
            fetch("/api/produits/" + id)
              .then((response) => response.json())
              .then((data) => (produitSelectionne.value = data));
          }

          function produitVide() {
            return { nom: "", description: "", lien_image: "https://picsum.photos/300/200", prix: null, tva: 20 };
          }

          function ajouterProduit() {
            fetch("/api/produits", {
              method: "POST",
              headers: { "Content-Type": "application/json", Accept: "application/json" },
              body: JSON.stringify(nouveauProduit.value),
            })
              .then((response) => response.json())
              .then((data) => {
                produits.value.push(data);
                nouveauProduit.value = produitVide();
              });
          }

          function commander(produit) {
            fetch("/api/commandes", {
              method: "POST",
              headers: { "Content-Type": "application/json", Accept: "application/json" },
              body: JSON.stringify({ idClient: idClient.value, idProduit: produit.id, quantite: 1 }),
            })
              .then((response) => response.json())
              .then(() => {
                message.value = produit.nom + " a été commandé 🎉";
                chargerCommandes();
              });
          }

          function chargerCommandes() {
            fetch("/api/commandes/" + idClient.value)
              .then((response) => response.json())
              .then((data) => (commandes.value = data));
          }

          function supprimerCommande(id) {
            fetch("/api/commandes/" + id, { method: "DELETE", headers: { Accept: "application/json" } })
              .then(() => chargerCommandes());
          }

          console.log("Ding ! 🍪 Votre code fonctionne !");
          chargerProduits();
          chargerCommandes();

          return {
            produits, produitSelectionne, nouveauProduit, idClient, commandes, message,
            prixTTC, voirProduit, ajouterProduit, commander, chargerCommandes, supprimerCommande,
          };
        },
      }).mount("#app");
    </script>
  </body>
</html>
```

:::

Votre boutique est complète, c'est le moment de faire un commit.

## Créer un client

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

## Authentification d'un client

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

### Vous êtes en avance ?

Quelques pistes pour la boutique, sans aide cette fois :

- Une vraie connexion : remplacez le champ « Numéro de client » par un formulaire email / mot de passe qui appelle votre route `POST /api/client/authentification`. En cas de succès, gardez le client renvoyé dans une `ref` et utilisez son `id` ; en cas de `401`, affichez le message d'erreur (regardez `response.ok` ou `response.status` avant le `.json()`).
- Choisir la quantité avant de commander.
- Afficher le total des commandes du client avec `computed`, qui s'importe en plus de `ref` : `import { createApp, ref, computed } from ...`.
- Si vous faites la partie Sanctum ci-dessous : envoyez le token dans chaque requête avec l'en-tête `Authorization: "Bearer " + token`.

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

Rechargez votre boutique. Plus aucun produit ! La console (<kbd>F12</kbd>) affiche `Cannot read properties of null (reading 'id')`.

::: details Question : pourquoi la boutique ne fonctionne plus ?

La boutique attendait un **tableau** de produits, elle reçoit maintenant un **objet**. `produits.value = data` range tout l'objet dans `produits`, et le `v-for` parcourt alors ses valeurs : `2`, le tableau `data`, des URL, `null`… Sur `null`, `produit.id` plante.

C'est le revers d'une API : changer le format d'une réponse casse **tous** ses clients (la boutique, l'application mobile…). Dans une vraie API publique, on éviterait de le faire sans prévenir.

:::

Adaptons `chargerProduits` : elle reçoit le numéro de la page à charger, et range les trois clés utiles. Il faut aussi deux nouvelles `ref`, `page` et `dernierePage` :

```js
const page = ref(1);
const dernierePage = ref(1);

function chargerProduits(numero) {
  fetch("/api/produits?page=" + numero + "&par_page=6")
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
- Sous la grille des produits, ajoutez un bouton « Précédent », le texte « Page 2 / 3 » et un bouton « Suivant ».
- « Précédent » est désactivé sur la première page, « Suivant » sur la dernière (attribut `:disabled`).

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

Un dernier détail : `ajouterProduit` fait toujours un `produits.value.push(data)`. Le nouveau produit s'affiche donc en bas de la page courante, alors qu'en base il est à la fin, sur la dernière page. Ce n'est pas grave, au prochain changement de page il retrouve sa place.

N'oubliez pas de faire un commit.

```sh
git add .
git commit -m "Pagination de la liste des produits (API et boutique VueJS)"
```

## Aller plus loin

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

En Bonus, nous avons aussi vu comment utiliser les méthodes `where()` et `with()` pour filtrer les résultats, et `paginate()` pour découper une liste en pages (en validant les paramètres reçus). Nous avons également vu comment il était possible de sécuriser nos routes avec Laravel Sanctum.

Avec `boutique.html` vous avez également écrit votre premier client : une interface VueJS qui ne connaît de votre application que ses routes et son JSON. C'est tout l'intérêt d'une API, une application mobile pourra demain consommer exactement les mêmes routes.

Côté client, la suite :

- VueJS pour le web : [créer une application Web complète avec VueJS 3](/tp/vuejs3/application.md) (Vite, composants, routeur).
- Flutter pour le mobile.

Vous avez un exemple d'application [Flutter utilisant une API](/tp/flutter/sample_code.md). Vous pouvez vous en inspirer pour réaliser votre application.

<iframe src="https://giphy.com/embed/m9eG1qVjvN56H0MXt8" width="295" height="480" frameBorder="0" class="giphy-embed" allowFullScreen></iframe>