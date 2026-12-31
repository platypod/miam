import { createI18n } from 'vue-i18n'

const fr = {
  nav: { ideas: 'Idées', week: 'Semaine', shopping: 'Courses', recipes: 'Recettes', places: 'Adresses', household: 'Foyer', settings: 'Réglages' },
  common: { save: 'Enregistrer', cancel: 'Annuler', delete: 'Supprimer', back: 'Retour', name: 'Nom', email: 'E-mail', password: 'Mot de passe', copy: 'Copier le lien', copied: 'Copié', loading: 'Chargement…', retry: 'Réessayer', share: 'Partager', saved: 'Enregistré' },
  login: {
    tagline: 'Vos repas, à la maison et au restaurant', sso: 'Se connecter avec {name}', submit: 'Se connecter',
    setup: 'Première installation', setupHelp: "Créez le premier compte administrateur. Le code est dans les journaux du serveur.", code: "Code d'installation",
    create: 'Créer mon compte', passwordHelp: '10 caractères au minimum',
  },
  join: {
    member: 'Rejoindre le foyer « {household} »', link: 'Relier un de vos foyers à « {household} »', account: 'Créer votre compte Miam',
    linkHelp: "Vous pourrez vous partager des recettes, une par une. Rien d'autre ne devient visible.", which: 'Quel foyer relier ?', accept: 'Accepter',
    needAccount: 'Connectez-vous ou créez un compte pour accepter.', needOwner: "Il faut être responsable d'un foyer pour le relier.", have: "J'ai déjà un compte", already: 'Vous êtes déjà connecté.', reopen: "Vous êtes connecté. Ouvrez à nouveau le lien d'invitation pour continuer.",
  },
  welcome: { title: 'Bienvenue, {name}', text: "Un foyer réunit les personnes qui mangent ensemble. Créez le vôtre, ou ouvrez le lien d'invitation que l'on vous a envoyé.", name: 'Nom du foyer', create: 'Créer le foyer' },
  recipes: {
    title: 'Recettes', add: 'Ajouter', empty: 'Aucune recette pour le moment.', sharedBy: 'Partagée par {name}', edit: 'Modifier', recipe: 'Titre', notes: 'Notes', source: 'Lien',
    servings: 'Portions', prep: 'Préparation (min)', cooking: 'Cuisson (min)', prepTime: 'Préparation {time}', cookTime: 'Cuisson {time}', ingredients: 'Ingrédients', ingredientLines: 'Ingrédients (un par ligne)', steps: 'Étapes', stepLines: 'Étapes (une par ligne)', tags: 'Étiquettes', tagsHint: 'hiver, rapide, végétarien', search: 'Titre, étiquette ou ingrédient', noMatch: 'Aucune recette ne correspond.',
    fewer: 'Diminuer', more: 'Augmenter', check: 'À vérifier', toCheck: "{n} ligne n'a pas été comprise. Touchez-la pour la corriger. | {n} lignes n'ont pas été comprises. Touchez-les pour les corriger.", fixLine: 'Corriger', written: 'Écrit : {text}', cook: 'Cuisiner pas à pas', open: 'Voir la recette originale',
    keep: 'Enregistrer une copie', drop: 'Retirer de ma liste', confirmDelete: 'Supprimer cette recette ? Les foyers avec qui elle est partagée ne la verront plus.', share: 'Partager avec', shareNone: "Reliez d'abord un autre foyer dans Réglages, Foyer.",
  },
  import: { link: "Lien d'une recette", button: 'Importer', done: "Recette lue. Relisez-la avant de l'enregistrer." },
  fix: { quantity: 'Quantité', unit: 'Unité', food: 'Aliment', unknown: 'Choisissez un aliment de la liste, ou laissez vide.', help: 'Miam retiendra cet aliment pour vos prochaines recettes. Laissez vide si la ligne est juste telle quelle.' },
  cook: { step: 'Étape {n} sur {total}', previous: 'Précédent', next: 'Suivant', finish: 'Terminé', start: 'Minuteur {time}', timer: 'Étape {n}', done: 'Temps écoulé', stop: 'Arrêter', none: "Cette recette n'a pas d'étapes." },
  units: { g: 'g', kg: 'kg', mg: 'mg', ml: 'ml', cl: 'cl', dl: 'dl', l: 'l', tbsp: 'cuillère à soupe', tsp: 'cuillère à café', piece: 'morceau', slice: 'tranche', clove: 'gousse', pinch: 'pincée', packet: 'sachet ou paquet', can: 'boîte', jar: 'pot', carton: 'brique', bottle: 'bouteille', glass: 'verre', cup: 'tasse', bunch: 'bouquet ou botte', sprig: 'branche ou brin', leaf: 'feuille', handful: 'poignée', knob: 'noix', cube: 'cube', bar: 'tablette', stick: 'bâton', roll: 'rouleau', ball: 'boule', head: 'tête', ladle: 'louche', drizzle: 'filet', drop: 'goutte', capful: 'bouchon', zest: 'zeste', cm: 'cm', oz: 'once', lb: 'livre', },
  photo: { add: 'Ajouter une photo', change: 'Changer la photo', remove: 'Retirer' },
  kinds: { restaurant: 'Restaurant', fast_food: 'Restauration rapide', cafe: 'Café', bar: 'Bar', ice_cream: 'Glacier', pub: 'Pub', biergarten: 'Brasserie en plein air', food_court: 'Espace de restauration' },
  places: {
    title: 'Adresses', add: 'Ajouter une adresse', empty: "Aucune adresse pour le moment. Découvrez ce qu'il y a autour de vous, ou importez vos listes.", search: 'Nom d’un restaurant, ville, étiquette', noMatch: 'Aucune adresse ne correspond.', map: 'Carte',
    to_try: 'À essayer', visited: 'Déjà visitée', favourite: 'Favorites', open: 'Ouvert maintenant', openNow: 'Ouvert', closedNow: 'Fermé', hoursUnknown: 'Horaires inconnus', hours: 'Horaires des 7 prochains jours', hoursSource: 'Selon OpenStreetMap. Appelez en cas de doute.',
    takeaway: 'À emporter', moreOnMaps: 'Photos, menu et avis : voir le site du restaurant ou Google Maps.',
    locate: 'À situer sur la carte', notOnMap: '{n} adresse à situer sur la carte. | {n} adresses à situer sur la carte.', call: 'Appeler', website: 'Site web', google: 'Google Maps', source: "Lien d'origine", phone: 'Téléphone', address: 'Adresse', cuisine: 'Cuisine', addCuisine: 'Ajouter…',
    rating: 'Note', status: 'État', isFavourite: 'Adresse favorite', tagsHint: 'terrasse, anniversaire', find: 'Nom du lieu ou lien de carte', findHint: 'Le Petit Zinc Lyon, ou https://…', lookUp: 'Chercher', byHand: 'Saisir à la main', anAddress: 'Adresse postale', nothingFound: 'Rien trouvé.',
    tapMap: 'Touchez la carte pour situer le lieu.', moveMap: 'Touchez la carte pour corriger la position.', confirmDelete: 'Supprimer cette adresse et toutes ses visites ?', shareHelp: "L'autre foyer voit la note et vos remarques, jamais vos visites.",
  },
  opinion: { title: 'Votre avis', note: 'Remarque', dishName: 'Nom du plat' },
  visits: {
    title: 'Visites détaillées', help: 'Pour garder la date, les personnes, les prix ou des photos. Le prix sert aux idées de repas avec un budget.', add: 'Ajouter une visite', date: 'Date', people: 'Personnes présentes', guests: 'Invités', guestsHint: 'Ana, Bo', with: 'Avec {names}', dishes: 'Plats', dish: 'Plat', addDish: 'Ajouter un plat', price: 'Prix (€)', total: 'Total payé (€)', sum: 'Total : {sum}', confirmDelete: 'Supprimer cette visite ?',
  },
  publicRecipes: {
    mine: 'Mes recettes', title: 'Découvrir', search: 'Plat ou ingrédient', kinds: { meal: 'Plats', starter: 'Entrées', dessert: 'Desserts', any: 'Tout' }, with: 'Avec un de ces ingrédients', timeHelp: 'Les recettes sans durée indiquée ne sont pas affichées.', count: 'Aucune recette. | {n} recette. | {n} recettes.', removed: "{n} recette masquée pour une allergie ou un régime. | {n} recettes masquées pour une allergie ou un régime.",
    keep: 'Ajouter à mes recettes', kept: 'Dans mes recettes', more: 'Voir plus', empty: "Les recettes sont en cours de chargement. Revenez dans quelques minutes.", stepsLater: "Les étapes seront lues sur le site au moment de l'ajout.", from: 'Source : {source}', elsewhere: "Chercher sur d'autres sites", elsewhereHelp: "Ces sites s'ouvrent à part. Pour importer une recette, copiez son lien dans « Ajouter », ou partagez la page vers Miam.",
    sources: { wikibooks: 'Wikibooks', metro: 'METRO', mangerbouger: 'Manger Bouger' }, credits: { wikibooks: 'Livre de cuisine de Wikibooks, licence CC BY-SA 4.0', metro: 'METRO France, Licence Ouverte 2.0', mangerbouger: 'mangerbouger.fr, droits réservés Santé publique France' },
  },
  discover: {
    title: 'Découvrir', aroundMe: 'Autour de moi', orAddress: 'Ou autour de', around: 'Autour de : {where}', aroundYou: 'Autour de votre position', radius: 'Distance', kind: 'Type', all: 'Tous', vegetarian: 'Végétarien', vegan: 'Végan', count: 'Aucun lieu. | {n} lieu. | {n} lieux.',
    partial: "Les lieux dont l'information manque ne sont pas affichés.", keep: 'Enregistrer', saved: 'Enregistrée', source: 'Données :',
  },
  placeSearch: { name: 'Nom du restaurant', title: 'Résultats', others: 'Autres restaurants', nearest: 'Du plus proche au plus loin. Ajoutez la ville pour chercher ailleurs.', everywhere: 'Dans toute la France. Ajoutez la ville pour préciser.', anyDistance: 'Toutes', hidden: 'Les filtres masquent des résultats.', noFilter: 'Retirer les filtres', missing: 'Introuvable ?', byHand: 'Ajouter avec une adresse, un lien ou à la main' },
  placeImport: {
    short: 'Importer', title: 'Importer mes adresses', how: 'Où trouver ces fichiers ?', google: "Google : sur takeout.google.com, choisissez « Enregistré » et « Maps (vos adresses) », puis envoyez ici le fichier .zip.", mapstr: 'Mapstr : Profil, Réglages, Exporter mes données. Envoyez ensemble les deux fichiers reçus par e-mail (CSV et GeoJSON).',
    files: 'Fichiers', read: 'Lire', near: "Les listes de Google ne contiennent pas les positions. Pour mieux retrouver les lieux, indiquez d'abord votre position dans", sure: 'Reconnues', sureHelp: 'Le nom et la position correspondent à un lieu connu.', guessed: 'Trouvées par le nom', guessedHelp: 'Vérifiez la ville : un autre lieu peut porter le même nom.',
    unknown: 'Non reconnues', unknownHelp: "Peut-être pas un restaurant, ou un lieu que nous ne connaissons pas. Cochez celles à enregistrer.", noPosition: 'Position inconnue', known: '{n} adresse déjà enregistrée. | {n} adresses déjà enregistrées.', all: 'Tout cocher', none: 'Tout décocher',
    status: 'Les adresses sans indication sont', save: 'Importer {n} adresse | Importer {n} adresses', done: 'Ajoutées : {added}. Déjà présentes : {skipped}.',
  },
  amounts: { g: 'g', kg: 'kg', mg: 'mg', ml: 'ml', cl: 'cl', dl: 'dl', l: 'l', cm: 'cm', tbsp: 'cuillère à soupe | cuillères à soupe', tsp: 'cuillère à café | cuillères à café', piece: 'morceau | morceaux', slice: 'tranche | tranches', clove: 'gousse | gousses', pinch: 'pincée | pincées', packet: 'sachet | sachets', can: 'boîte | boîtes', jar: 'pot | pots', carton: 'brique | briques', bottle: 'bouteille | bouteilles', glass: 'verre | verres', cup: 'tasse | tasses', bunch: 'botte | bottes', sprig: 'brin | brins', leaf: 'feuille | feuilles', handful: 'poignée | poignées', knob: 'noix | noix', cube: 'cube | cubes', bar: 'tablette | tablettes', stick: 'bâton | bâtons', roll: 'rouleau | rouleaux', ball: 'boule | boules', head: 'tête | têtes', ladle: 'louche | louches', drizzle: 'filet | filets', drop: 'goutte | gouttes', capful: 'bouchon | bouchons', zest: 'zeste | zestes', oz: 'once | onces', lb: 'livre | livres' },
  aisles: { produce: 'Fruits et légumes', bakery: 'Boulangerie', meat: 'Viande', fish: 'Poisson', dairy: 'Frais', grocery: 'Épicerie', canned: 'Conserves', condiments: 'Huiles et condiments', spices: 'Épices', baking: 'Farine, sucre et pâtisserie', drinks: 'Boissons', alcohol: 'Vins et alcools', other: 'Autres', frozen: 'Surgelés', home: 'Déjà chez vous', staples: 'Probablement déjà chez vous' },
  week: {
    title: 'Semaine', previous: 'Semaine précédente', next: 'Semaine suivante', today: "aujourd'hui", lunch: 'Midi', dinner: 'Soir', meal: 'Repas', add: 'Ajouter au menu', remove: 'Retirer du menu', leftoverOf: 'Restes : {title}', for: 'pour {n}', out: 'au restaurant', closed: 'fermé ce jour-là',
    kind: { recipe: 'Recette', place: 'Adresse', leftover: 'Restes', text: 'Autre' }, search: { recipe: 'Chercher une recette', place: 'Chercher une adresse', leftover: 'Nom du plat', text: 'Pique-nique, invitation…' }, write: 'Ajouter « {title} »',
    listFollows: 'Ses ingrédients sont sur la liste de courses : elle suivra vos changements, sauf pour ce qui est déjà acheté.',
  },
  shopping: {
    title: 'Courses', add: 'Ajouter à la liste', hint: 'Lait, 6 œufs…', empty: 'La liste est vide.', allDone: 'Tous les articles sont dans le panier.', basket: 'Dans le panier', clear: 'Vider', suggestions: 'Suggestions', past: 'Déjà achetés', common: 'Articles courants', more: 'Voir toutes les suggestions', fewer: 'Réduire', removed: 'Terminé',
    fromPlan: "Ajouter les ingrédients de {n} plat prévu | Ajouter les ingrédients de {n} plats prévus", plan: 'Ingrédients du menu', until: "Repas d'aujourd'hui au", untick: 'Décochez ce que vous avez déjà.', nothing: "Aucun plat prévu à ajouter jusqu'à cette date.", noIngredients: 'Sans ingrédients notés : {titles}.', save: 'Ajouter {n} article | Ajouter {n} articles',
  },
  stock: {
    title: 'Réserves', add: 'Ajouter aux réserves', empty: 'Rien pour le moment. Ce que vous cochez dans les courses arrive ici.', check: 'À vérifier', soon: 'À consommer rapidement', fridge: 'Réfrigérateur', freezer: 'Congélateur', pantry: 'Placard',
    checkHelp: "Ces dates sont passées. En cas de doute, surtout pour la viande, le poisson et les restes, ne consommez pas ces produits.", about: 'à consommer vers le {date}', before: "jusqu'au {date}", passed: 'date dépassée : {date}', until: "Jusqu'au", place: 'Rangement',
    finished: 'Terminé', stillGood: 'Toujours consommable', gone: '{name} : retiré.', buyAgain: 'Ajouter à la liste', undo: 'Annuler', thawed: 'Décongelé : ne pas recongeler.', ideas: 'Recettes pour les utiliser', uses: 'Avec {foods}', urgent: '{n} produit à consommer rapidement ou à vérifier | {n} produits à consommer rapidement ou à vérifier',
  },
  cooked: {
    title: 'Plat cuisiné : {title}', button: 'Marquer comme cuisiné', ask: 'Cuisiné', eaten: 'Terminé', done: 'Fait', leftovers: 'Portions restantes', fridge: 'Réfrigérateur (3 jours)', finished: 'Ingrédients terminés', help: 'Proposition de Miam, à corriger si besoin.', left: 'il en reste {amount} environ',
  },
  tonight: {
    title: 'Idées de repas', idea: 'Voir des idées de repas', home: 'À la maison', out: 'Au restaurant', where: { any: 'Les deux', home: 'À la maison', out: 'Au restaurant' }, who: 'Convives', filters: 'Filtres', time: 'Temps maximum', budget: 'Par personne', locate: 'Chercher aussi à proximité',
    unfilled: 'Allergies non renseignées : {names}. Miam ne peut pas en tenir compte.', already: 'Déjà au menu : {titles}.', eat: 'Choisir', compare: 'Comparer', listed: 'Sélectionné', decide: 'Comparer les {n} idées', others: "Voir plus d'idées",
    overHelp: 'Les choix suivants passent avant les préférences de chacun, pour cette recherche seulement. Les allergies sont toujours prises en compte.', diet: 'Régime pour tous', eachDiet: 'Celui de chacun', with: 'Avec un de ces ingrédients (à la maison)', no_tastes: 'Ignorer les goûts de chacun', no_diets: 'Ignorer les régimes de chacun', known: 'Seulement mes recettes et mes adresses', reset: 'Réinitialiser les filtres', chosenDiet: 'Régime choisi',
    nothing: 'Rien à proposer. Ajoutez des recettes ou des adresses, ou élargissez les limites.', removedTitle: 'Non proposés :', rules: 'Comment Miam choisit', rulesHelp: "Chaque idée gagne ou perd des points. Miam montre les meilleures, avec toujours au moins un repas à la maison et un restaurant quand les deux existent. À égalité, l'ordre change chaque jour.",
    why: {
      in_season: 'de saison : {foods}', out_season: 'hors saison : {foods}', dish_out: 'goûté au restaurant ({place}), jamais cuisiné', waiting: 'à essayer depuis le {date}',
      leftover: 'restes à finir', expires: 'à consommer rapidement', uses_soon: 'à consommer rapidement : {foods}', all_home: 'tous les ingrédients sont chez vous', missing: '{n} ingrédient à acheter ({foods}) | {n} ingrédients à acheter ({foods}…)', minutes: '{n}', minutes_unknown: 'durée inconnue', likes: '{people} aime : {foods}', dislikes: "{people} n'aime pas : {foods}",
      recent: 'mangé le {date}', long_ago: 'pas mangé depuis le {date}', planned: 'déjà prévu le {date}', open: 'ouvert', hours_unknown: 'horaires inconnus', maybe_closed: 'peut-être fermé (fermé à cette période en {years})', announced: 'fermeture annoncée sur leur site', near: 'à {distance}', cuisine: 'cuisine aimée : {cuisines}', diet_unknown: 'plats végétariens non confirmés', favourite: 'favorite', rating: 'noté {n}/5', to_try: 'à essayer', price: 'environ {n} par personne', price_unknown: 'prix inconnu', new_place: 'nouvelle adresse', new_recipe: 'nouvelle recette',
    },
    removed: { not_asked: '{n} sans rapport avec vos filtres', gone: '{n} peut-être fermé définitivement | {n} peut-être fermés définitivement', allergy: '{n} pour une allergie ou un régime', not_a_meal: '{n} dessert ou goûter (étiquette « plat » pour le proposer) | {n} desserts ou goûters (étiquette « plat » pour les proposer)', time: '{n} trop long | {n} trop longs', far: '{n} trop loin', closed: '{n} fermé | {n} fermés', budget: '{n} trop cher | {n} trop chers' },
    rule: { announced: 'Fermeture annoncée sur leur site', maybe_closed: 'Peut-être fermé, comme les années passées', in_season: 'Par aliment de saison (deux au plus)', out_season: 'Par aliment hors saison (deux au plus)', dish_out: 'Goûté au restaurant, jamais cuisiné', waiting: 'À essayer depuis plus de six mois', leftover: 'Restes', expires: 'À consommer demain au plus tard', uses_soon: 'Par aliment à consommer rapidement', all_home: 'Tous les ingrédients sont chez vous', missing: 'Par ingrédient à acheter', likes: 'Par aliment aimé', dislikes: "Par personne qui n'aime pas", recent: 'Mangé ces derniers jours', long_ago: 'Pas mangé depuis six semaines', planned: 'Déjà prévu cette semaine', check: 'Allergie à vérifier', favourite: 'Adresse favorite', rating: 'Note au-dessus de 3 (en dessous : retiré)', to_try: 'Adresse à essayer', cuisine: 'Cuisine aimée', near: 'À proximité', new_place: 'Adresse que vous ne connaissez pas', new_recipe: 'Recette que vous ne connaissez pas', hours_unknown: 'Horaires inconnus' },
  },
  season: { filter: 'De saison', now: 'En {month} : {foods}.', good: 'De saison en {month} : {foods}.', bad: 'Hors saison en {month} : {foods}.' },
  nutrition: {
    each: '≈ {n} kcal par portion', whole: '≈ {n} kcal pour toute la recette', none: 'Valeurs nutritionnelles inconnues', protein: 'Protéines', carbs: 'Glucides', fat: 'Lipides', fibre: 'Fibres', missing: 'Non compté :', tooMany: 'Trop de lignes sans poids connu pour donner un chiffre :',
    help: "Estimation d'après les ingrédients crus et des poids habituels, pas un conseil de santé. Source : table Ciqual 2020, Anses.",
  },
  again: { title: 'Cuisiner ce plat à la maison', pick: 'Une de nos recettes', link: 'Relier', write: 'Ajouter une recette', web: 'Chercher sur le web', query: 'recette', help: 'Trouvé sur le web ? Copiez le lien, puis « Ajouter une recette ».', ours: 'Notre recette : {title}', inspired: 'Goûté au restaurant' },
  closure: {
    title: 'À vérifier', short: { closed: 'peut-être fermé définitivement', gone: "n'est plus sur OpenStreetMap", renamed: 'a changé de nom' }, closed: 'Peut-être fermé définitivement, ou changé de propriétaire : fermeture enregistrée le {date} au registre des entreprises.', gone: "Ce lieu n'est plus sur OpenStreetMap : il a peut-être fermé.", renamed: 'OpenStreetMap l’appelle maintenant « {name} ».',
    stillOpen: 'Toujours ouvert', sameName: 'Garder notre nom', waiting: 'À essayer depuis le {date}', follow: 'Être prévenu en cas de fermeture', followHelp: 'Retrouvez ce lieu dans le registre des entreprises (France). Sa position y est envoyée, sans votre nom.', look: 'Chercher au registre', none: 'Rien trouvé au registre à cet endroit.', thisOne: "C'est celui-ci", closedOn: 'Fermé le {date}',
  },
  verdict: { contains: 'contient {what}.', check: 'à vérifier : {what}.', not_found: 'rien trouvé dans les ingrédients écrits.', empty: 'à vérifier, aucun ingrédient connu.', unread: 'Non compris : {lines}.', ask: 'Allergies de {name} : demandez sur place.', offline: 'Allergies non vérifiées : pas de connexion.' },
  allergens: { gluten: 'Gluten', milk: 'Lait', eggs: 'Œufs', nuts: 'Fruits à coque', peanuts: 'Arachide', soy: 'Soja', fish: 'Poisson', crustaceans: 'Crustacés', molluscs: 'Mollusques', sesame: 'Sésame', mustard: 'Moutarde', celery: 'Céleri', sulphites: 'Sulfites', lupin: 'Lupin' },
  diets: { vegetarian: 'Végétarien', vegan: 'Végan', pescatarian: 'Pas de viande, mais du poisson', no_pork: 'Sans porc', no_alcohol: 'Sans alcool' },
  people: {
    title: 'Goûts et allergies', private: 'Visible par votre foyer seulement. Jamais partagé, ni montré dans un vote.', unfilled: 'Pas encore rempli', guest: 'invité', addGuest: 'Ajouter un invité', noAllergy: 'Aucune allergie indiquée', allergicTo: 'Allergies : {list}', dislikesList: "N'aime pas : {list}",
    allergies: 'Allergies', otherAllergy: 'Allergie à un autre aliment', warning: "Miam lit les ingrédients écrits dans vos recettes. Il ne remplace pas la lecture des étiquettes, et ne sait rien des traces.", diets: 'Régimes', tastes: 'Goûts', dislikes: "N'aime pas", likes: 'Aime', cuisines: 'Cuisines préférées au restaurant',
    unknownFood: 'Choisissez un aliment de la liste.', clear: 'Effacer', confirmGuest: 'Supprimer {name} ?', confirmClear: 'Effacer le profil de {name}, allergies comprises ?',
  },
  decide: { title: 'Aide au choix', help: 'Réunissez de 2 à 10 idées, puis choisissez par vote, au hasard ou par duels.', hint: 'Recette, adresse ou autre idée', vote: 'Voter', wheel: 'Tirage au sort', duel: 'Duels', spin: 'Lancer le tirage', again: 'Relancer', left: 'Encore {n} duel | Encore {n} duels', or: 'ou', decided: 'Résultat' },
  vote: {
    title: 'Votes', defaultTitle: 'Choix du repas', question: 'Question', duration: 'Ouvert pendant', hours: '{n} heure | {n} heures', days: '{n} jour | {n} jours', who: 'Toute personne qui a le lien peut répondre, sans compte. Elle ne voit que ce vote.', create: 'Créer le vote', sendLink: 'Envoyez ce lien. Pas besoin de compte pour répondre.', mine: 'Voter', close: 'Terminer le vote', confirmDelete: 'Supprimer ce vote ?', breakTie: 'Départager',
    yes: 'Oui', ok: 'Pourquoi pas', no: 'Non', help: '« Non » écarte une idée pour tout le monde.', yourName: 'Votre prénom', send: 'Voter', change: 'Changer ma réponse', until: "ouvert jusqu'au {date}", closed: 'terminé', leads: 'en tête', wins: 'gagne', tied: 'à égalité', countYes: '{n} oui', countOk: '{n} pourquoi pas', countNo: '{n} refus | {n} refus',
    voters: '{n} réponse : {names} | {n} réponses : {names}', nobody: "Personne n'a encore répondu.", count: '{n} réponse | {n} réponses', allRefused: 'Tout a été refusé. Proposez d’autres idées.',
  },
  siteNotices: {
    title: 'Fermeture annoncée sur leur site', sure: 'Fermeture indiquée par leur site', short: 'Fermeture annoncée', today: 'Leur site annonce une fermeture aujourd’hui.', reading: 'Lecture de leur site…', see: 'Voir leur site', confirm: 'Confirmer', dismiss: 'Ignorer',
    hours: 'Horaires lus sur leur site. Ils peuvent avoir changé.',
  },
  home: {
    title: 'Adresse du foyer', help: 'Les recherches de restaurants partent de cette adresse, pour tous les membres du foyer. Si un téléphone partage sa position, elle est utilisée à la place.', address: 'Adresse ou ville', change: 'Changer d’adresse', find: 'Chercher', here: 'Utiliser ma position', set: 'Indiquer l’adresse du foyer', back: 'Autour du foyer',
  },
  closedDays: {
    title: 'Fermetures exceptionnelles', add: 'Ajouter une fermeture', first: 'Premier jour', last: 'Dernier jour', one: 'Le {first}', range: 'Du {first} au {last}', none: 'Aucune fermeture à venir signalée.', past: 'Fermetures passées', maybe: 'Peut-être fermé', today: 'Peut-être fermé aujourd’hui : fermé à la même période en {years}.', seen: 'Fermé à la même période en {years}.', confirm: 'Préciser les dates', habit: 'Une fermeture passée est utile aussi : Miam vous préviendra à la même période les années suivantes.', exceptional: 'Fermeture exceptionnelle', delete: 'Supprimer la fermeture : {when}',
    public: 'Congés, travaux, jour férié… Visible par toutes les personnes qui utilisent Miam, sans indiquer qui l’a ajoutée. Chacun peut la supprimer en cas d’erreur.', own: 'Cette adresse a été saisie à la main : seules les personnes qui la voient verront ses fermetures.',
  },
  look: {
    title: 'Apparence', theme: 'Thème', auto: 'Automatique', light: 'Clair', dark: 'Sombre', palette: 'Couleur', orange: 'Orange', green: 'Vert', blue: 'Bleu', purple: 'Violet', grey: 'Gris', text: 'Taille du texte', normal: 'Normale', large: 'Grande', larger: 'Très grande',
    start: "Page d'ouverture", help: 'Ces choix vous suivent sur tous vos appareils. Ils ne changent rien pour les autres.',
  },
  sync: { offline: 'Hors ligne.', waiting: '{n} changement sera envoyé dès le retour du réseau. | {n} changements seront envoyés dès le retour du réseau.', refused: "Un changement n'a pas pu être enregistré : la recette ou l'adresse n'existe sans doute plus.", loseChanges: "Des changements faits hors ligne n'ont pas encore été envoyés. Se déconnecter les efface. Continuer ?" },
  household: {
    members: 'Membres', membersHelp: 'Les membres partagent tout : recettes, adresses, avis, semaine et courses.', owner: 'Responsable', member: 'Membre', you: 'vous', makeOwner: 'Nommer responsable', makeMember: 'Rendre membre', remove: 'Retirer', leave: 'Quitter ce foyer',
    confirmRemove: 'Retirer {name} du foyer ?', confirmLeave: 'Quitter ce foyer ? Il faudra une nouvelle invitation pour revenir.', inviteMember: 'Inviter quelqu’un', links: 'Foyers reliés',
    linksHelp: 'Un foyer relié ne voit que les recettes que vous lui partagez.', noLinks: 'Aucun foyer relié.', inviteLink: 'Relier un foyer', unlink: 'Délier', confirmUnlink: 'Délier {name} ? Tous les partages entre vos deux foyers seront supprimés.',
    pending: 'Invitations en attente', pendingMember: 'Nouveau membre', pendingLink: 'Foyer à relier', expires: "jusqu'au {date}", revoke: 'Annuler', inviteReady: 'Envoyez ce lien. Il fonctionne une seule fois, pendant 7 jours.',
    rename: 'Renommer', switch: 'Changer de foyer', another: 'Créer un autre foyer', delete: 'Supprimer ce foyer', confirmDelete: 'Supprimer « {name} » et toutes ses données ? Cette action est définitive.',
  },
  settings: {
    title: 'Réglages', peopleHelp: 'Pour chaque membre et chaque invité', profile: 'Profil', language: 'Langue', logout: 'Se déconnecter', password: 'Changer le mot de passe', current: 'Mot de passe actuel', new: 'Nouveau mot de passe', phone: 'Vérifier ce téléphone', accounts: 'Comptes', inviteAccount: 'Inviter une personne',
    disable: 'Désactiver', enable: 'Réactiver', reset: 'Nouveau mot de passe', confirmReset: 'Remplacer le mot de passe de {name} ?', resetDone: 'Nouveau mot de passe de {name}, affiché une seule fois :', admin: 'administrateur', disabled: 'désactivé',
  },
  phone: {
    title: 'Vérifier ce téléphone', intro: 'Ce que ce navigateur permet à Miam. À ouvrir depuis chaque téléphone utilisé.', yes: 'Oui', no: 'Non',
    secure: 'Connexion sécurisée (HTTPS)', installed: "Ouvert depuis l'écran d'accueil", offline: 'Prêt pour le hors ligne', wake: "Garder l'écran allumé", push: 'Notifications', shareTarget: 'Partage direct vers Miam',
    shareAndroid: "Apparaît dans le menu Partager une fois l'application installée", shareIos: 'Pas possible sur iPhone : un raccourci ouvrira {url}', installHelp: "Certaines réponses changent après l'ajout à l'écran d'accueil.",
  },
  share: { title: 'Lien reçu', place: 'Ajouter une adresse', none: "Aucun lien trouvé dans ce partage.", create: 'Créer une recette' },
  errors: {
    position_refused: "Autorisez la position dans les réglages du navigateur, ou cherchez une adresse.", position_unknown: "Position introuvable. Cherchez plutôt une adresse.", address_not_found: 'Adresse introuvable.', place_exists: 'Cette adresse est déjà enregistrée.', link_no_place: "Ce lien ne dit pas de quel lieu il s'agit. Cherchez-le par son nom.",
    photo_too_large: 'Photo trop lourde (15 Mo au maximum).', not_a_photo: "Ce fichier n'est pas une photo lisible (JPEG, PNG ou WebP).", file_too_large: 'Fichier trop lourd (30 Mo au maximum).', import_file_unreadable: 'Ce fichier est illisible, trop gros, ou contient plus de 5 000 lieux.', import_file_empty: 'Aucun lieu trouvé dans ces fichiers.',
import_unreachable: "Impossible d'ouvrir cette page. Vérifiez le lien, ou saisissez la recette.", import_no_recipe: "Aucune recette trouvée sur cette page. Vous pouvez la saisir.", too_many_imports: "Trop d'imports. Réessayez dans une heure.",
    vote_over: "Ce vote n'existe plus.", vote_closed: 'Ce vote est terminé.', vote_full: 'Ce vote a déjà trop de réponses.', too_many_dishes: 'Trop de plats pour cette adresse.', too_many_closed_days: 'Trop de fermetures pour cette adresse. Supprimez-en une.', too_many_votes: 'Trop de votes en cours. Terminez-en un.',
    gate: 'Votre accès a expiré. Rechargez la page.', offline: 'Pas de connexion au serveur.', unknown: "Une erreur s'est produite.", invalid: 'Vérifiez les champs du formulaire.', signed_out: 'Votre session est terminée.', admin_only: 'Réservé aux administrateurs.', owner_only: 'Réservé aux responsables du foyer.',
    register_unreachable: 'Le registre des entreprises ne répond pas. Réessayez plus tard.', not_found: 'Introuvable.', wrong_credentials: 'E-mail ou mot de passe incorrect.', wrong_password: 'Mot de passe actuel incorrect.', wrong_setup_code: "Code d'installation incorrect.", too_many_attempts: "Trop d'essais. Réessayez dans 15 minutes.",
    account_disabled: 'Ce compte est désactivé.', email_taken: 'Un compte existe déjà avec cet e-mail.', last_owner: 'Nommez un autre responsable avant, ou supprimez le foyer.', invitation_invalid: "Cette invitation a expiré ou a déjà servi.",
    same_household: 'Un foyer ne peut pas être relié à lui-même.', already_joined: "C'est déjà fait.", not_yourself: 'Impossible sur votre propre compte.', oidc_failed: 'La connexion a échoué. Réessayez.', oidc_unreachable: 'Le service de connexion ne répond pas.', missing_header: 'Requête refusée.',
  },
}

const en: typeof fr = {
  nav: { ideas: 'Ideas', week: 'Week', shopping: 'Shopping', recipes: 'Recipes', places: 'Places', household: 'Household', settings: 'Settings' },
  common: { save: 'Save', cancel: 'Cancel', delete: 'Delete', back: 'Back', name: 'Name', email: 'Email', password: 'Password', copy: 'Copy link', copied: 'Copied', loading: 'Loading…', retry: 'Try again', share: 'Share', saved: 'Saved' },
  login: {
    tagline: 'Your meals, at home and eating out', sso: 'Sign in with {name}', submit: 'Sign in',
    setup: 'First installation', setupHelp: 'Create the first administrator account. The code is in the server logs.', code: 'Setup code',
    create: 'Create my account', passwordHelp: 'At least 10 characters',
  },
  join: {
    member: 'Join the household “{household}”', link: 'Link one of your households to “{household}”', account: 'Create your Miam account',
    linkHelp: 'You will be able to share recipes with each other, one at a time. Nothing else becomes visible.', which: 'Which household?', accept: 'Accept',
    needAccount: 'Sign in or create an account to accept.', needOwner: 'You must be an owner of a household to link it.', have: 'I already have an account', already: 'You are already signed in.', reopen: 'You are signed in. Open the invitation link again to continue.',
  },
  welcome: { title: 'Welcome, {name}', text: 'A household is the people who eat together. Create yours, or open the invitation link someone sent you.', name: 'Household name', create: 'Create household' },
  recipes: {
    title: 'Recipes', add: 'Add', empty: 'No recipes yet.', sharedBy: 'Shared by {name}', edit: 'Edit', recipe: 'Title', notes: 'Notes', source: 'Link',
    servings: 'Servings', prep: 'Preparation (min)', cooking: 'Cooking (min)', prepTime: 'Preparation {time}', cookTime: 'Cooking {time}', ingredients: 'Ingredients', ingredientLines: 'Ingredients (one per line)', steps: 'Steps', stepLines: 'Steps (one per line)', tags: 'Tags', tagsHint: 'winter, quick, vegetarian', search: 'Title, tag or ingredient', noMatch: 'No recipe matches.',
    fewer: 'Fewer', more: 'More', check: 'To check', toCheck: '{n} line was not understood. Tap it to correct it. | {n} lines were not understood. Tap them to correct them.', fixLine: 'Correct', written: 'Written: {text}', cook: 'Cook step by step', open: 'See the original recipe',
    keep: 'Keep a copy', drop: 'Remove from my list', confirmDelete: 'Delete this recipe? Households you shared it with will no longer see it.', share: 'Share with', shareNone: 'First link another household in Settings, Household.',
  },
  import: { link: 'Link to a recipe', button: 'Import', done: 'Recipe read. Check it before saving.' },
  fix: { quantity: 'Quantity', unit: 'Unit', food: 'Food', unknown: 'Choose a food from the list, or leave it empty.', help: 'Miam will remember this food for your next recipes. Leave it empty if the line is right as it is.' },
  cook: { step: 'Step {n} of {total}', previous: 'Previous', next: 'Next', finish: 'Done', start: 'Timer {time}', timer: 'Step {n}', done: "Time's up", stop: 'Stop', none: 'This recipe has no steps.' },
  units: { g: 'g', kg: 'kg', mg: 'mg', ml: 'ml', cl: 'cl', dl: 'dl', l: 'l', tbsp: 'tablespoon', tsp: 'teaspoon', piece: 'piece', slice: 'slice', clove: 'clove', pinch: 'pinch', packet: 'packet', can: 'can', jar: 'jar', carton: 'carton', bottle: 'bottle', glass: 'glass', cup: 'cup', bunch: 'bunch', sprig: 'sprig', leaf: 'leaf', handful: 'handful', knob: 'knob', cube: 'cube', bar: 'bar', stick: 'stick', roll: 'roll', ball: 'ball', head: 'head', ladle: 'ladle', drizzle: 'drizzle', drop: 'drop', capful: 'capful', zest: 'zest', cm: 'cm', oz: 'ounce', lb: 'pound', },
  photo: { add: 'Add a photo', change: 'Change the photo', remove: 'Remove' },
  kinds: { restaurant: 'Restaurant', fast_food: 'Fast food', cafe: 'Café', bar: 'Bar', ice_cream: 'Ice cream', pub: 'Pub', biergarten: 'Beer garden', food_court: 'Food court' },
  places: {
    title: 'Places', add: 'Add a place', empty: 'No places yet. Discover what is around you, or import your lists.', search: 'Name of a restaurant, town, tag', noMatch: 'No place matches.', map: 'Map',
    to_try: 'To try', visited: 'Visited', favourite: 'Favourites', open: 'Open now', openNow: 'Open', closedNow: 'Closed', hoursUnknown: 'Hours unknown', hours: 'Hours for the next 7 days', hoursSource: 'From OpenStreetMap. Call if in doubt.',
    takeaway: 'Takeaway', moreOnMaps: 'Photos, menu and reviews: see the restaurant’s site or Google Maps.',
    locate: 'Put it on the map', notOnMap: '{n} place is not on the map yet. | {n} places are not on the map yet.', call: 'Call', website: 'Website', google: 'Google Maps', source: 'Original link', phone: 'Phone', address: 'Address', cuisine: 'Cuisine', addCuisine: 'Add…',
    rating: 'Rating', status: 'State', isFavourite: 'Favourite place', tagsHint: 'terrace, birthday', find: 'Name of the place, or a map link', findHint: 'Le Petit Zinc Lyon, or https://…', lookUp: 'Search', byHand: 'Type it in', anAddress: 'Street address', nothingFound: 'Nothing found.',
    tapMap: 'Tap the map to place it.', moveMap: 'Tap the map to correct the position.', confirmDelete: 'Delete this place and all its visits?', shareHelp: 'The other household sees the rating and your notes, never your visits.',
  },
  opinion: { title: 'Your opinion', note: 'Note', dishName: 'Name of the dish' },
  visits: {
    title: 'Detailed visits', help: 'To keep the date, the people, the prices or photos. The price is used by meal ideas with a budget.', add: 'Add a visit', date: 'Date', people: 'People present', guests: 'Guests', guestsHint: 'Ana, Bo', with: 'With {names}', dishes: 'Dishes', dish: 'Dish', addDish: 'Add a dish', price: 'Price (€)', total: 'Total paid (€)', sum: 'Total: {sum}', confirmDelete: 'Delete this visit?',
  },
  publicRecipes: {
    mine: 'My recipes', title: 'Discover', search: 'Dish or ingredient (in French)', kinds: { meal: 'Main dishes', starter: 'Starters', dessert: 'Desserts', any: 'All' }, with: 'With one of these ingredients', timeHelp: 'Recipes that give no time are not shown.', count: 'No recipe. | {n} recipe. | {n} recipes.', removed: '{n} recipe hidden for an allergy or a diet. | {n} recipes hidden for an allergy or a diet.',
    keep: 'Add to my recipes', kept: 'In my recipes', more: 'See more', empty: 'The recipes are being loaded. Come back in a few minutes.', stepsLater: 'The steps will be read on the site when you add it.', from: 'Source: {source}', elsewhere: 'Search other sites', elsewhereHelp: 'These sites open separately. To import a recipe, copy its link into “Add”, or share the page to Miam.',
    sources: { wikibooks: 'Wikibooks', metro: 'METRO', mangerbouger: 'Manger Bouger' }, credits: { wikibooks: 'Livre de cuisine by Wikibooks, CC BY-SA 4.0', metro: 'METRO France, Licence Ouverte 2.0', mangerbouger: 'mangerbouger.fr, all rights reserved Santé publique France' },
  },
  discover: {
    title: 'Discover', aroundMe: 'Around me', orAddress: 'Or around', around: 'Around: {where}', aroundYou: 'Around your position', radius: 'Distance', kind: 'Type', all: 'All', vegetarian: 'Vegetarian', vegan: 'Vegan', count: 'No places. | {n} place. | {n} places.',
    partial: 'Places with that information missing are not shown.', keep: 'Keep', saved: 'Saved', source: 'Data:',
  },
  placeSearch: { name: 'Name of the restaurant', title: 'Results', others: 'Other restaurants', nearest: 'Nearest first. Add the town to search elsewhere.', everywhere: 'All over France. Add the town to narrow it down.', anyDistance: 'Any', hidden: 'The filters hide some results.', noFilter: 'Remove the filters', missing: 'Not found?', byHand: 'Add it with an address, a link or by hand' },
  placeImport: {
    short: 'Import', title: 'Import my places', how: 'Where do I find these files?', google: 'Google: on takeout.google.com, choose “Saved” and “Maps (your places)”, then send the .zip file here.', mapstr: 'Mapstr: Profile, Settings, Export my data. Send both files you get by email together (CSV and GeoJSON).',
    files: 'Files', read: 'Read', near: 'Google lists do not hold positions. To find places better, first say where you are in', sure: 'Recognised', sureHelp: 'The name and position match a known place.', guessed: 'Found by name', guessedHelp: 'Check the town: another place may have the same name.',
    unknown: 'Not recognised', unknownHelp: 'Maybe not a restaurant, or a place we do not know. Tick those to keep.', noPosition: 'Position unknown', known: '{n} place already saved. | {n} places already saved.', all: 'Tick all', none: 'Untick all',
    status: 'Places without a state are', save: 'Import {n} place | Import {n} places', done: 'Added: {added}. Already there: {skipped}.',
  },
  amounts: { g: 'g', kg: 'kg', mg: 'mg', ml: 'ml', cl: 'cl', dl: 'dl', l: 'l', cm: 'cm', tbsp: 'tablespoon | tablespoons', tsp: 'teaspoon | teaspoons', piece: 'piece | pieces', slice: 'slice | slices', clove: 'clove | cloves', pinch: 'pinch | pinches', packet: 'packet | packets', can: 'can | cans', jar: 'jar | jars', carton: 'carton | cartons', bottle: 'bottle | bottles', glass: 'glass | glasses', cup: 'cup | cups', bunch: 'bunch | bunches', sprig: 'sprig | sprigs', leaf: 'leaf | leaves', handful: 'handful | handfuls', knob: 'knob | knobs', cube: 'cube | cubes', bar: 'bar | bars', stick: 'stick | sticks', roll: 'roll | rolls', ball: 'ball | balls', head: 'head | heads', ladle: 'ladle | ladles', drizzle: 'drizzle | drizzles', drop: 'drop | drops', capful: 'capful | capfuls', zest: 'zest | zests', oz: 'ounce | ounces', lb: 'pound | pounds' },
  aisles: { produce: 'Fruit and vegetables', bakery: 'Bakery', meat: 'Meat', fish: 'Fish', dairy: 'Chilled', grocery: 'Groceries', canned: 'Canned food', condiments: 'Oils and condiments', spices: 'Spices', baking: 'Flour, sugar and baking', drinks: 'Drinks', alcohol: 'Wine and spirits', other: 'Other', frozen: 'Frozen', home: 'Already at home', staples: 'Probably at home already' },
  week: {
    title: 'Week', previous: 'Previous week', next: 'Next week', today: 'today', lunch: 'Lunch', dinner: 'Dinner', meal: 'Meal', add: 'Add to the plan', remove: 'Remove from the plan', leftoverOf: 'Leftovers: {title}', for: 'for {n}', out: 'eating out', closed: 'closed that day',
    kind: { recipe: 'Recipe', place: 'Place', leftover: 'Leftovers', text: 'Other' }, search: { recipe: 'Find a recipe', place: 'Find a place', leftover: 'Name of the dish', text: 'Picnic, invitation…' }, write: 'Add “{title}”',
    listFollows: 'Its ingredients are on the shopping list, which will follow your changes, except for what is already bought.',
  },
  shopping: {
    title: 'Shopping', add: 'Add to the list', hint: 'Milk, 6 eggs…', empty: 'The list is empty.', allDone: 'Everything is in the basket.', basket: 'In the basket', clear: 'Empty', suggestions: 'Suggestions', past: 'Bought before', common: 'Common items', more: 'See all suggestions', fewer: 'Show fewer', removed: 'Done',
    fromPlan: 'Add the ingredients of {n} planned dish | Add the ingredients of {n} planned dishes', plan: 'Ingredients for the plan', until: 'Meals from today until', untick: 'Untick what you already have.', nothing: 'No planned dish to add until that date.', noIngredients: 'No ingredients written: {titles}.', save: 'Add {n} item | Add {n} items',
  },
  stock: {
    title: 'Supplies', add: 'Add to supplies', empty: 'Nothing yet. What you tick while shopping lands here.', check: 'To check', soon: 'Eat soon', fridge: 'Fridge', freezer: 'Freezer', pantry: 'Cupboard',
    checkHelp: 'These dates have passed. If in doubt, above all for meat, fish and leftovers, do not eat it.', about: 'eat by about {date}', before: 'until {date}', passed: 'date passed: {date}', until: 'Until', place: 'Storage',
    finished: 'Finished', stillGood: 'Still good', gone: '{name}: removed.', buyAgain: 'Put on the list', undo: 'Undo', thawed: 'Thawed: do not freeze again.', ideas: 'Recipes that use them', uses: 'With {foods}', urgent: '{n} item to eat soon or check | {n} items to eat soon or check',
  },
  cooked: {
    title: 'Dish cooked: {title}', button: 'Mark as cooked', ask: 'Cooked', eaten: 'Finished', done: 'Done', leftovers: 'Portions left', fridge: 'Fridge (3 days)', finished: 'Finished ingredients', help: 'Suggested by Miam, correct it if needed.', left: 'about {amount} left',
  },
  tonight: {
    title: 'Meal ideas', idea: 'See meal ideas', home: 'At home', out: 'Eating out', where: { any: 'Both', home: 'At home', out: 'Eating out' }, who: 'People eating', filters: 'Filters', time: 'Time at most', budget: 'Each', locate: 'Also search nearby',
    unfilled: 'Allergies not filled in: {names}. Miam cannot take them into account.', already: 'Already planned: {titles}.', eat: 'Choose', compare: 'Compare', listed: 'Selected', decide: 'Compare the {n} ideas', others: 'More ideas',
    overHelp: "These choices come before people's preferences, for this search only. Allergies always count.", diet: 'Diet for everyone', eachDiet: "Each person's own", with: 'With one of these ingredients (at home)', no_tastes: "Ignore everyone's tastes", no_diets: "Ignore everyone's diets", known: 'Only my recipes and places', reset: 'Reset the filters', chosenDiet: 'Chosen diet',
    nothing: 'Nothing to suggest. Add recipes or places, or widen the limits.', removedTitle: 'Not suggested:', rules: 'How Miam chooses', rulesHelp: 'Each idea wins or loses points. Miam shows the best ones, always with at least one meal at home and one restaurant when both exist. When level, the order changes every day.',
    why: {
      in_season: 'in season: {foods}', out_season: 'out of season: {foods}', dish_out: 'tasted at {place}, never cooked', waiting: 'to try since {date}',
      leftover: 'leftovers to finish', expires: 'eat soon', uses_soon: 'uses food to eat soon: {foods}', all_home: 'everything is at home', missing: '{n} ingredient to buy ({foods}) | {n} ingredients to buy ({foods}…)', minutes: '{n}', minutes_unknown: 'time unknown', likes: '{people} likes: {foods}', dislikes: '{people} dislikes: {foods}',
      recent: 'eaten on {date}', long_ago: 'not eaten since {date}', planned: 'already planned on {date}', open: 'open', hours_unknown: 'hours unknown', maybe_closed: 'maybe closed (it was at this time in {years})', announced: 'closure announced on their website', near: '{distance} away', cuisine: 'favourite cuisine: {cuisines}', diet_unknown: 'vegetarian dishes not confirmed', favourite: 'favourite', rating: 'rated {n}/5', to_try: 'to try', price: 'about {n} each', price_unknown: 'price unknown', new_place: 'new place', new_recipe: 'new recipe',
    },
    removed: { not_asked: '{n} outside your filters', gone: '{n} maybe closed for good', allergy: '{n} for an allergy or a diet', not_a_meal: '{n} dessert or snack (tag it “main” to include it) | {n} desserts or snacks (tag them “main” to include them)', time: '{n} too long', far: '{n} too far', closed: '{n} closed', budget: '{n} too expensive' },
    rule: { announced: 'Closure announced on their website', maybe_closed: 'Maybe closed, as in past years', in_season: 'Per food in season (two at most)', out_season: 'Per food out of season (two at most)', dish_out: 'Tasted eating out, never cooked', waiting: 'To try for over six months', leftover: 'Leftovers', expires: 'To finish by tomorrow', uses_soon: 'Per food to eat soon', all_home: 'Everything is at home', missing: 'Per ingredient to buy', likes: 'Per food someone likes', dislikes: 'Per person who dislikes it', recent: 'Eaten in the last few days', long_ago: 'Not eaten for six weeks', planned: 'Already planned this week', check: 'Allergy to check', favourite: 'Favourite place', rating: 'Rating above 3 (below: taken away)', to_try: 'Place to try', cuisine: 'Favourite cuisine', near: 'Very close', new_place: 'Place you do not know', new_recipe: 'Recipe you do not know', hours_unknown: 'Hours unknown' },
  },
  season: { filter: 'In season', now: 'In {month}: {foods}.', good: 'In season in {month}: {foods}.', bad: 'Out of season in {month}: {foods}.' },
  nutrition: {
    each: '≈ {n} kcal per serving', whole: '≈ {n} kcal for the whole recipe', none: 'Nutrition unknown', protein: 'Protein', carbs: 'Carbohydrates', fat: 'Fat', fibre: 'Fibre', missing: 'Not counted:', tooMany: 'Too many lines without a known weight to give a figure:',
    help: 'An estimate from raw ingredients and usual weights, not health advice. Source: Ciqual 2020 table, Anses.',
  },
  again: { title: 'Cook it at home', pick: 'One of our recipes', link: 'Link', write: 'Add a recipe', web: 'Search the web', query: 'recipe', help: 'Found one on the web? Copy its link, then “Add a recipe”.', ours: 'Our recipe: {title}', inspired: 'Tasted eating out' },
  closure: {
    title: 'To check', short: { closed: 'maybe closed for good', gone: 'no longer on OpenStreetMap', renamed: 'changed its name' }, closed: 'Maybe closed for good, or under a new owner: closure recorded on {date} in the company register.', gone: 'This place is no longer on OpenStreetMap: it may have closed.', renamed: 'OpenStreetMap now calls it “{name}”.',
    stillOpen: 'Still open', sameName: 'Keep our name', waiting: 'To try since {date}', follow: 'Be told if it closes', followHelp: 'Find this place in the company register (France). Its position is sent there, without your name.', look: 'Search the register', none: 'Nothing in the register at this spot.', thisOne: 'This one', closedOn: 'Closed on {date}',
  },
  verdict: { contains: 'contains {what}.', check: 'to check: {what}.', not_found: 'nothing found in the written ingredients.', empty: 'to check, no known ingredient.', unread: 'Not understood: {lines}.', ask: 'Allergies of {name}: ask on site.', offline: 'Allergies not checked: no connection.' },
  allergens: { gluten: 'Gluten', milk: 'Milk', eggs: 'Eggs', nuts: 'Tree nuts', peanuts: 'Peanuts', soy: 'Soy', fish: 'Fish', crustaceans: 'Crustaceans', molluscs: 'Molluscs', sesame: 'Sesame', mustard: 'Mustard', celery: 'Celery', sulphites: 'Sulphites', lupin: 'Lupin' },
  diets: { vegetarian: 'Vegetarian', vegan: 'Vegan', pescatarian: 'Fish but no meat', no_pork: 'No pork', no_alcohol: 'No alcohol' },
  people: {
    title: 'Tastes and allergies', private: 'Seen by your household only. Never shared, nor shown in a vote.', unfilled: 'Not filled in yet', guest: 'guest', addGuest: 'Add a guest', noAllergy: 'No allergy given', allergicTo: 'Allergies: {list}', dislikesList: 'Dislikes: {list}',
    allergies: 'Allergies', otherAllergy: 'Allergy to another food', warning: 'Miam reads the ingredients written in your recipes. It does not replace reading labels, and knows nothing about traces.', diets: 'Diets', tastes: 'Tastes', dislikes: 'Dislikes', likes: 'Likes', cuisines: 'Favourite cuisines when eating out',
    unknownFood: 'Choose a food from the list.', clear: 'Clear', confirmGuest: 'Delete {name}?', confirmClear: 'Clear the profile of {name}, allergies included?',
  },
  decide: { title: 'Help me choose', help: 'Gather 2 to 10 ideas, then choose by vote, at random or by duels.', hint: 'Recipe, place or another idea', vote: 'Vote', wheel: 'Random draw', duel: 'Duels', spin: 'Draw', again: 'Draw again', left: '{n} duel left | {n} duels left', or: 'or', decided: 'Result' },
  vote: {
    title: 'Votes', defaultTitle: 'Choice of meal', question: 'Question', duration: 'Open for', hours: '{n} hour | {n} hours', days: '{n} day | {n} days', who: 'Anyone with the link can answer, without an account. They see this vote only.', create: 'Create the vote', sendLink: 'Send this link. No account needed to answer.', mine: 'Vote', close: 'Close the vote', confirmDelete: 'Delete this vote?', breakTie: 'Break the tie',
    yes: 'Yes', ok: 'Why not', no: 'No', help: '“No” rules an idea out for everyone.', yourName: 'Your first name', send: 'Vote', change: 'Change my answer', until: 'open until {date}', closed: 'closed', leads: 'ahead', wins: 'wins', tied: 'tied', countYes: '{n} yes', countOk: '{n} why not', countNo: '{n} refusal | {n} refusals',
    voters: '{n} answer: {names} | {n} answers: {names}', nobody: 'Nobody has answered yet.', count: '{n} answer | {n} answers', allRefused: 'Everything was refused. Suggest other ideas.',
  },
  siteNotices: {
    title: 'Closure announced on their website', sure: 'Closure given by their website', short: 'Closure announced', today: 'Their website announces a closure today.', reading: 'Reading their website…', see: 'See their website', confirm: 'Confirm', dismiss: 'Ignore',
    hours: 'Hours read on their website. They may have changed.',
  },
  home: {
    title: 'Household address', help: 'Restaurant searches start from this address, for everyone in the household. When a phone shares its position, that is used instead.', address: 'Address or town', change: 'Change the address', find: 'Search', here: 'Use my position', set: 'Set the household address', back: 'Around the household',
  },
  closedDays: {
    title: 'Exceptional closures', add: 'Add a closure', first: 'First day', last: 'Last day', one: 'On {first}', range: 'From {first} to {last}', none: 'No upcoming closure reported.', past: 'Past closures', maybe: 'Maybe closed', today: 'Maybe closed today: it was closed at this time of the year in {years}.', seen: 'Closed at this time of the year in {years}.', confirm: 'Set the dates', habit: 'A past closure helps too: Miam will warn you at the same time of the year from then on.', exceptional: 'Exceptional closure', delete: 'Delete the closure: {when}',
    public: 'Holidays, works, a bank holiday… Seen by everyone who uses Miam, without saying who added it. Anyone can delete it if it is wrong.', own: 'This place was typed in by hand: only people who can see it will see its closures.',
  },
  look: {
    title: 'Appearance', theme: 'Theme', auto: 'Automatic', light: 'Light', dark: 'Dark', palette: 'Colour', orange: 'Orange', green: 'Green', blue: 'Blue', purple: 'Purple', grey: 'Grey', text: 'Text size', normal: 'Normal', large: 'Large', larger: 'Very large',
    start: 'Opening page', help: 'These choices follow you on all your devices. They change nothing for others.',
  },
  sync: { offline: 'Offline.', waiting: '{n} change will be sent when the network is back. | {n} changes will be sent when the network is back.', refused: 'One change could not be saved: the recipe or place is probably gone.', loseChanges: 'Changes made offline have not been sent yet. Signing out erases them. Continue?' },
  household: {
    members: 'Members', membersHelp: 'Members share everything: recipes, places, opinions, week and shopping.', owner: 'Owner', member: 'Member', you: 'you', makeOwner: 'Make owner', makeMember: 'Make member', remove: 'Remove', leave: 'Leave this household',
    confirmRemove: 'Remove {name} from the household?', confirmLeave: 'Leave this household? You will need a new invitation to come back.', inviteMember: 'Invite someone', links: 'Linked households',
    linksHelp: 'A linked household only sees the recipes you share with it.', noLinks: 'No linked household.', inviteLink: 'Link a household', unlink: 'Unlink', confirmUnlink: 'Unlink {name}? Everything shared between your two households will stop being shared.',
    pending: 'Pending invitations', pendingMember: 'New member', pendingLink: 'Household to link', expires: 'until {date}', revoke: 'Cancel', inviteReady: 'Send this link. It works once, for 7 days.',
    rename: 'Rename', switch: 'Switch household', another: 'Create another household', delete: 'Delete this household', confirmDelete: 'Delete “{name}” and all its data? This cannot be undone.',
  },
  settings: {
    title: 'Settings', peopleHelp: 'For each member and guest', profile: 'Profile', language: 'Language', logout: 'Sign out', password: 'Change password', current: 'Current password', new: 'New password', phone: 'Check this phone', accounts: 'Accounts', inviteAccount: 'Invite a person',
    disable: 'Disable', enable: 'Enable', reset: 'New password', confirmReset: 'Replace the password of {name}?', resetDone: 'New password for {name}, shown only once:', admin: 'administrator', disabled: 'disabled',
  },
  phone: {
    title: 'Check this phone', intro: 'What this browser lets Miam do. Open it on each phone you use.', yes: 'Yes', no: 'No',
    secure: 'Secure connection (HTTPS)', installed: 'Opened from the home screen', offline: 'Ready for offline use', wake: 'Keep the screen on', push: 'Notifications', shareTarget: 'Share straight to Miam',
    shareAndroid: 'Appears in the Share menu once the app is installed', shareIos: 'Not possible on iPhone: a Shortcut will open {url}', installHelp: 'Some answers change once the app is on the home screen.',
  },
  share: { title: 'Link received', place: 'Add a place', none: 'No link found in what was shared.', create: 'Create a recipe' },
  errors: {
    position_refused: 'Allow location in the browser settings, or search for an address.', position_unknown: 'Cannot find your position. Search for an address instead.', address_not_found: 'Address not found.', place_exists: 'This place is already saved.', link_no_place: 'This link does not say which place it is. Search for it by name.',
    photo_too_large: 'Photo too large (15 MB at most).', not_a_photo: 'This file is not a readable photo (JPEG, PNG or WebP).', file_too_large: 'File too large (30 MB at most).', import_file_unreadable: 'This file is unreadable, too large, or holds more than 5,000 places.', import_file_empty: 'No place found in these files.',
import_unreachable: 'Cannot open this page. Check the link, or type the recipe.', import_no_recipe: 'No recipe found on this page. You can type it.', too_many_imports: 'Too many imports. Try again in an hour.',
    vote_over: 'This vote no longer exists.', vote_closed: 'This vote is over.', vote_full: 'This vote has too many answers already.', too_many_dishes: 'Too many dishes for this place.', too_many_closed_days: 'Too many closures for this place. Delete one first.', too_many_votes: 'Too many votes are open. Close one first.',
    gate: 'Your access has expired. Reload the page.', offline: 'Cannot reach the server.', unknown: 'Something went wrong.', invalid: 'Check the form fields.', signed_out: 'Your session has ended.', admin_only: 'Administrators only.', owner_only: 'Household owners only.',
    register_unreachable: 'The company register does not answer. Try again later.', not_found: 'Not found.', wrong_credentials: 'Wrong email or password.', wrong_password: 'Wrong current password.', wrong_setup_code: 'Wrong setup code.', too_many_attempts: 'Too many attempts. Try again in 15 minutes.',
    account_disabled: 'This account is disabled.', email_taken: 'An account already uses this email.', last_owner: 'Name another owner first, or delete the household.', invitation_invalid: 'This invitation has expired or was already used.',
    same_household: 'A household cannot be linked to itself.', already_joined: 'Already done.', not_yourself: 'Not possible on your own account.', oidc_failed: 'Sign-in failed. Try again.', oidc_unreachable: 'The sign-in service is not responding.', missing_header: 'Request refused.',
  },
}

export type Language = 'fr' | 'en'
const dates = { long: { day: 'numeric', month: 'long', year: 'numeric' }, weekday: { weekday: 'long', day: 'numeric' }, short: { day: 'numeric', month: 'short' }, moment: { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' } } as const
const numbers = { money: { style: 'currency', currency: 'EUR' } } as const
export const i18n = createI18n({ legacy: false, locale: navigator.language.startsWith('fr') ? 'fr' : 'en', fallbackLocale: 'en', messages: { fr, en },
  datetimeFormats: { fr: dates, en: dates }, numberFormats: { fr: numbers, en: numbers },
})

export function setLanguage(language: Language) {
  i18n.global.locale.value = language
  document.documentElement.lang = language
}
setLanguage(i18n.global.locale.value as Language)
