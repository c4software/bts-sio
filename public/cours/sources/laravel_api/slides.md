# Des API avec Laravel

## Du JSON, pas du HTML

Par [Valentin Brosseau](https://github.com/c4software) / [@c4software](http://twitter.com/c4software)

---

## Jusqu'ici

Vos contrôleurs retournent des pages **HTML**.

Question : et si le client n'était pas un navigateur ?

---

## Le client peut être…

- Une application mobile (Android, iOS, Flutter).
- Un autre serveur.
- Une TV, une montre, une voiture…

Aucun d'eux ne veut de votre HTML.

---

## L'API

Le serveur ne renvoie que **la donnée**, le client s'occupe de l'affichage.

```
            ┌→  Site web
API (JSON) ─┼→  Application mobile
            └→  N'importe quel client
```

Une seule API, autant de clients que vous voulez.

---

## Pourquoi JSON ?

```json
{ "nom": "Clavier", "prix": 49.90 }
```

- Universel : tous les langages savent le lire.
- Léger et lisible.

C'est le format standard des API du web.

---

## Dans Laravel

```php
function liste() {
    return response()->json(Produit::all());
}
```

La route va dans `routes/api.php`. C'est tout : votre première API.

---

## REST : les verbes HTTP

| Verbe    | Action    |
| -------- | --------- |
| `GET`    | Lire      |
| `POST`   | Créer     |
| `PUT`    | Modifier  |
| `DELETE` | Supprimer |

L'URL désigne la ressource, le verbe dit quoi en faire.

---

## Question

Un `GET`, le navigateur sait faire.

Mais comment tester un `POST` ou un `DELETE` sans formulaire ?

---

## Postman

Un outil pour construire des requêtes HTTP à la main : verbe, URL, corps JSON.

Vous construisez votre « cahier de tests » et rejouez chaque requête à volonté. Un standard en entreprise.

---

## Question

Postman, c'est pour le développeur.

Mais **qui** affiche les produits à l'utilisateur ?

---

## Un client

Une page web qui ne connaît de Laravel **que** son API.

- La page se charge (vide).
- Le JavaScript demande la donnée à l'API : c'est l'**Ajax**.
- VueJS construit l'affichage à partir du JSON.

---

## fetch

```js
fetch("http://localhost:8000/api/produits")
  .then((response) => response.json())
  .then((data) => (produits.value = data));
```

Pas de Blade, pas de rechargement de page.

---

## À votre avis ?

```js
fetch("http://localhost:8000/api/produits").then(...);
console.log("Et moi ?");
```

Qui s'exécute en premier ?

---

## Le console.log !

La réponse arrive **plus tard** : c'est l'asynchrone.

- `fetch` renvoie une **promesse**.
- Le `.then` est appelé par le navigateur quand la réponse est là.

---

## Afficher le JSON ?

Avec l'Ajax, vous avez construit le HTML à la main : `innerHTML += …`

Un produit ajouté, une commande supprimée, la page suivante…

**Qui met la page à jour ?**

---

## VueJS

Vous changez les **données**, VueJS met la **page** à jour.

```html
<article v-for="produit in produits" :key="produit.id">
  <h3>{{ produit.nom }}</h3>
</article>
```

`produits.value = data`… et les cartes apparaissent.

---

## Ça vous rappelle quelque chose ?

| VueJS | Blade |
| ----- | ----- |
| `{{ produit.nom }}` | `{{ $produit->nom }}` |
| `v-for` | `@foreach` |
| `v-if` | `@if` |
| `@click`, `v-model` | aucun |

---

## Question

Blade affiche aussi des données.

Quelle différence ?

---

## Serveur ou navigateur

- **Blade** : sur le serveur, une fois. Un changement ? On recharge la page.
- **VueJS** : dans le navigateur, tant que la page est ouverte. Seul ce qui change est redessiné.

---

## Dans le TP

Deux projets dans `ma-boutique/` : `api/` (Laravel, port `8000`) et `client/` (la boutique, port `5500`).

- **une page par fonctionnalité** : `liste.html`, `produit.html`, `ajouter.html`, `commandes.html` ;
- construite **au fil des routes**.

Chaque route créée est utilisée tout de suite 😉

---

## Question

La page vient de `localhost:5500`, les données de `localhost:8000`.

Le navigateur va-t-il laisser faire ?

---

## CORS

Deux ports, deux **origines**. Le navigateur ne donne la réponse à la page que si le serveur l'autorise :

```
Access-Control-Allow-Origin: http://localhost:5500
```

Laravel autorise `*` par défaut sur `api/*`.

---

## Une règle du navigateur

- Le serveur reçoit la requête et répond : c'est le navigateur qui bloque.
- Postman, `curl`, une appli mobile ne sont pas des navigateurs : ils l'ignorent.
- CORS protège les visiteurs, pas l'API.

---

## Et les jointures ?

```php
Commande::where('id_client', $id)->with('produit')->get();
```

Le `with()` embarque le produit **dans** le JSON de chaque commande.

Le client (web ou mobile) reçoit tout en une seule requête.

---

## Question

10 000 produits dans la base.

`Produit::all()`, une bonne idée ?

---

## La pagination

```php
return response()->json(Produit::paginate(10));
```

- Le client demande une page : `/api/produits?page=2`.
- La réponse est un **objet** : on y lit `data`, `current_page`, `last_page`.
- Les paramètres reçus (`par_page`…) se **valident**.

---

## Une nouvelle table ?

```sh
php artisan code:models --table=favoris
```

`--table` lit une seule table et n'écrit que son modèle. Mais un modèle existant est réécrit **depuis la base**… et perd ce que vous y aviez ajouté.

Un commit avant, un `git diff` après 😉

---

## Dernière question

Votre API est en ligne.

**Qui** peut l'appeler ?

---

## Tout le monde !

Une API sans protection est publique. La solution : le **token**.

- Le client s'authentifie une fois, reçoit un token.
- Chaque requête suivante présente ce token (`Authorization: Bearer …`).

C'est le rôle de **Sanctum**, le bonus du TP.

---

## Récapitulatif

- Une API renvoie de la **donnée** (JSON), pas de la présentation.
- Une API = plusieurs clients (web, mobile…).
- `response()->json()` + `routes/api.php` : la base dans Laravel.
- **REST** : les verbes HTTP donnent le sens.
- **Postman** pour tester, un **token** pour protéger.
- Un client VueJS consomme l'API avec `fetch` : asynchrone, promesses.
- Client et API sur deux origines : **CORS**.
- VueJS : on change les **données** (`ref`), la page suit.
- Une longue liste se **pagine** : `paginate()`.

---

## Des questions ?

Place au TP 🚀
