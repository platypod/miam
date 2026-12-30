import { createI18n } from 'vue-i18n'

const fr = {
  nav: { week: 'Semaine', shopping: 'Courses', recipes: 'Recettes', places: 'Adresses', household: 'Foyer', settings: 'Réglages' },
  common: { save: 'Enregistrer', cancel: 'Annuler', delete: 'Supprimer', back: 'Retour', name: 'Nom', email: 'E-mail', password: 'Mot de passe', copy: 'Copier le lien', copied: 'Copié', loading: 'Chargement…', retry: 'Réessayer', saved: 'Enregistré' },
  login: {
    tagline: 'Quoi manger, à la maison ou dehors ?', sso: 'Se connecter avec {name}', submit: 'Se connecter',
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
    keep: 'Garder une copie', drop: 'Retirer de ma liste', confirmDelete: 'Supprimer cette recette ? Les foyers avec qui elle est partagée ne la verront plus.', share: 'Partager avec', shareNone: "Reliez d'abord un autre foyer depuis l'onglet Foyer.",
  },
  import: { link: "Lien d'une recette", button: 'Importer', done: "Recette lue. Relisez-la avant de l'enregistrer." },
  fix: { quantity: 'Quantité', unit: 'Unité', food: 'Aliment', unknown: 'Choisissez un aliment de la liste, ou laissez vide.', help: 'Miam retiendra cet aliment pour vos prochaines recettes. Laissez vide si la ligne est juste telle quelle.' },
  cook: { step: 'Étape {n} sur {total}', previous: 'Précédent', next: 'Suivant', finish: 'Terminé', start: 'Minuteur {time}', timer: 'Étape {n}', done: "C'est prêt", stop: 'Arrêter', none: "Cette recette n'a pas d'étapes." },
  units: { g: 'g', kg: 'kg', mg: 'mg', ml: 'ml', cl: 'cl', dl: 'dl', l: 'l', tbsp: 'cuillère à soupe', tsp: 'cuillère à café', piece: 'morceau', slice: 'tranche', clove: 'gousse', pinch: 'pincée', packet: 'sachet ou paquet', can: 'boîte', jar: 'pot', carton: 'brique', bottle: 'bouteille', glass: 'verre', cup: 'tasse', bunch: 'bouquet ou botte', sprig: 'branche ou brin', leaf: 'feuille', handful: 'poignée', knob: 'noix', cube: 'cube', bar: 'tablette', stick: 'bâton', roll: 'rouleau', ball: 'boule', head: 'tête', ladle: 'louche', drizzle: 'filet', drop: 'goutte', capful: 'bouchon', zest: 'zeste', cm: 'cm', oz: 'once', lb: 'livre', },
  photo: { add: 'Ajouter une photo', change: 'Changer la photo', remove: 'Retirer' },
  kinds: { restaurant: 'Restaurant', fast_food: 'Rapide', cafe: 'Café', bar: 'Bar', ice_cream: 'Glacier' },
  places: {
    title: 'Adresses', add: 'Ajouter une adresse', empty: "Aucune adresse pour le moment. Découvrez ce qu'il y a autour de vous, ou importez vos listes.", search: 'Nom, ville, cuisine ou étiquette', noMatch: 'Aucune adresse ne correspond.', map: 'Carte',
    to_try: 'À essayer', visited: 'Déjà testée', favourite: 'Favorites', open: 'Ouvert maintenant', openNow: 'Ouvert', closedNow: 'Fermé', hoursUnknown: 'Horaires inconnus', hours: 'Horaires des 7 prochains jours', hoursSource: 'Selon OpenStreetMap. Appelez en cas de doute.',
    locate: 'À situer sur la carte', notOnMap: '{n} adresse à situer sur la carte. | {n} adresses à situer sur la carte.', call: 'Appeler', website: 'Site web', google: 'Google Maps', source: "Lien d'origine", phone: 'Téléphone', address: 'Adresse', cuisine: 'Cuisine', addCuisine: 'Ajouter…',
    rating: 'Note', status: 'État', isFavourite: 'Adresse favorite', tagsHint: 'terrasse, anniversaire', find: 'Nom du lieu ou lien de carte', findHint: 'Le Petit Zinc Lyon, ou https://…', lookUp: 'Chercher', byHand: 'Saisir à la main', anAddress: 'Adresse postale', nothingFound: 'Rien trouvé.',
    tapMap: 'Touchez la carte pour situer le lieu.', moveMap: 'Touchez la carte pour corriger la position.', confirmDelete: 'Supprimer cette adresse et toutes ses visites ?', shareHelp: "L'autre foyer voit la note et vos remarques, jamais vos visites.",
  },
  visits: {
    title: 'Visites', add: 'Noter une visite', date: 'Date', people: 'Qui était là ?', guests: 'Invités', guestsHint: 'Ana, Bo', with: 'Avec {names}', dishes: 'Plats', dish: 'Plat', addDish: 'Ajouter un plat', price: 'Prix (€)', total: 'Total payé (€)', sum: 'Total : {sum}', confirmDelete: 'Supprimer cette visite ?',
  },
  discover: {
    title: 'Découvrir', aroundMe: 'Autour de moi', orAddress: 'Ou autour de', around: 'Autour de : {where}', aroundYou: 'Autour de votre position', radius: 'Distance', kind: 'Type', all: 'Tous', vegetarian: 'Végétarien', vegan: 'Végan', count: 'Aucun lieu. | {n} lieu. | {n} lieux.',
    partial: "Les lieux dont l'information manque ne sont pas affichés.", keep: 'Garder', saved: 'Enregistrée', source: 'Données :',
  },
  placeImport: {
    short: 'Importer', title: 'Importer mes adresses', how: 'Où trouver ces fichiers ?', google: "Google : sur takeout.google.com, choisissez « Enregistré » et « Maps (vos adresses) », puis envoyez ici le fichier .zip.", mapstr: 'Mapstr : Profil, Réglages, Exporter mes données. Envoyez ensemble les deux fichiers reçus par e-mail (CSV et GeoJSON).',
    files: 'Fichiers', read: 'Lire', near: "Les listes de Google ne contiennent pas les positions. Pour mieux retrouver les lieux, indiquez d'abord où vous êtes dans", sure: 'Reconnues', sureHelp: 'Le nom et la position correspondent à un lieu connu.', guessed: 'Trouvées par le nom', guessedHelp: 'Vérifiez la ville : un autre lieu peut porter le même nom.',
    unknown: 'Non reconnues', unknownHelp: "Peut-être pas un restaurant, ou un lieu que nous ne connaissons pas. Cochez celles à garder.", noPosition: 'Position inconnue', known: '{n} adresse déjà enregistrée. | {n} adresses déjà enregistrées.', all: 'Tout cocher', none: 'Tout décocher',
    status: 'Les adresses sans indication sont', save: 'Importer {n} adresse | Importer {n} adresses', done: 'Ajoutées : {added}. Déjà présentes : {skipped}.',
  },
  amounts: { g: 'g', kg: 'kg', mg: 'mg', ml: 'ml', cl: 'cl', dl: 'dl', l: 'l', cm: 'cm', tbsp: 'cuillère à soupe | cuillères à soupe', tsp: 'cuillère à café | cuillères à café', piece: 'morceau | morceaux', slice: 'tranche | tranches', clove: 'gousse | gousses', pinch: 'pincée | pincées', packet: 'sachet | sachets', can: 'boîte | boîtes', jar: 'pot | pots', carton: 'brique | briques', bottle: 'bouteille | bouteilles', glass: 'verre | verres', cup: 'tasse | tasses', bunch: 'botte | bottes', sprig: 'brin | brins', leaf: 'feuille | feuilles', handful: 'poignée | poignées', knob: 'noix | noix', cube: 'cube | cubes', bar: 'tablette | tablettes', stick: 'bâton | bâtons', roll: 'rouleau | rouleaux', ball: 'boule | boules', head: 'tête | têtes', ladle: 'louche | louches', drizzle: 'filet | filets', drop: 'goutte | gouttes', capful: 'bouchon | bouchons', zest: 'zeste | zestes', oz: 'once | onces', lb: 'livre | livres' },
  aisles: { produce: 'Fruits et légumes', bakery: 'Boulangerie', meat: 'Viande', fish: 'Poisson', dairy: 'Frais', grocery: 'Épicerie', canned: 'Conserves', condiments: 'Huiles et condiments', spices: 'Épices', baking: 'Farine, sucre et pâtisserie', drinks: 'Boissons', alcohol: 'Vins et alcools', other: 'Autres', frozen: 'Surgelés', home: 'Déjà à la maison', staples: 'Vous en avez sûrement' },
  week: {
    title: 'Semaine', previous: 'Semaine précédente', next: 'Semaine suivante', today: "aujourd'hui", lunch: 'Midi', dinner: 'Soir', meal: 'Repas', add: 'Mettre au menu', remove: 'Retirer du menu', leftoverOf: 'Restes : {title}', for: 'pour {n}', out: 'dehors',
    kind: { recipe: 'Recette', place: 'Adresse', leftover: 'Restes', text: 'Autre' }, search: { recipe: 'Chercher une recette', place: 'Chercher une adresse', leftover: 'Restes de quoi ?', text: 'Chez Ana, pique-nique…' }, write: 'Noter « {title} »',
    listFollows: 'Ses ingrédients sont sur la liste de courses : elle suivra vos changements, sauf pour ce qui est déjà acheté.',
  },
  shopping: {
    title: 'Courses', add: 'Ajouter à la liste', hint: 'Lait, 6 œufs…', empty: 'La liste est vide.', allDone: 'Tout est dans le panier.', basket: 'Dans le panier', clear: 'Vider',
    fromPlan: "Ajouter les ingrédients de {n} plat prévu | Ajouter les ingrédients de {n} plats prévus", plan: 'Ingrédients du menu', until: "Repas d'aujourd'hui au", untick: 'Décochez ce que vous avez déjà.', nothing: "Aucun plat prévu à ajouter jusqu'à cette date.", noIngredients: 'Sans ingrédients notés : {titles}.', save: 'Ajouter {n} article | Ajouter {n} articles',
  },
  stock: {
    title: 'À la maison', add: 'Ajouter à la maison', empty: 'Rien pour le moment. Ce que vous cochez dans les courses arrive ici.', check: 'Encore là ?', soon: 'À manger vite', fridge: 'Frigo', freezer: 'Congélateur', pantry: 'Placard',
    checkHelp: "Ces dates sont passées. En cas de doute, surtout pour la viande, le poisson et les restes, ne mangez pas.", about: 'à manger vers le {date}', before: "jusqu'au {date}", passed: 'date dépassée : {date}', until: "Jusqu'au", place: 'Où ?',
    finished: 'Fini', stillGood: 'Encore bon', gone: '{name} : retiré.', buyAgain: 'Mettre sur la liste', undo: 'Annuler', thawed: 'Décongelé : ne pas recongeler.', ideas: 'Pour les utiliser', uses: 'Avec {foods}', urgent: '{n} chose à manger vite ou à vérifier | {n} choses à manger vite ou à vérifier',
  },
  cooked: {
    title: "{title} : c'est cuisiné", button: "C'est cuisiné", ask: 'Cuisiné ?', eaten: 'Mangé ?', done: 'Fait', leftovers: 'Portions restantes', fridge: 'Frigo (3 jours)', finished: "Qu'est-ce qui est fini ?", help: 'Miam propose, corrigez si besoin.', left: 'il en reste {amount} environ',
  },
  sync: { offline: 'Hors ligne.', waiting: '{n} changement sera envoyé dès le retour du réseau. | {n} changements seront envoyés dès le retour du réseau.', refused: "Un changement n'a pas pu être enregistré : la recette ou l'adresse n'existe sans doute plus.", loseChanges: "Des changements faits hors ligne n'ont pas encore été envoyés. Se déconnecter les efface. Continuer ?" },
  household: {
    members: 'Membres', owner: 'Responsable', member: 'Membre', you: 'vous', makeOwner: 'Nommer responsable', makeMember: 'Rendre membre', remove: 'Retirer', leave: 'Quitter ce foyer',
    confirmRemove: 'Retirer {name} du foyer ?', confirmLeave: 'Quitter ce foyer ? Il faudra une nouvelle invitation pour revenir.', inviteMember: 'Inviter quelqu’un', links: 'Foyers reliés',
    linksHelp: 'Un foyer relié ne voit que les recettes que vous lui partagez.', noLinks: 'Aucun foyer relié.', inviteLink: 'Relier un foyer', unlink: 'Délier', confirmUnlink: 'Délier {name} ? Tous les partages entre vos deux foyers seront supprimés.',
    pending: 'Invitations en attente', pendingMember: 'Nouveau membre', pendingLink: 'Foyer à relier', expires: "jusqu'au {date}", revoke: 'Annuler', inviteReady: 'Envoyez ce lien. Il fonctionne une seule fois, pendant 7 jours.',
    rename: 'Renommer', switch: 'Changer de foyer', another: 'Créer un autre foyer', delete: 'Supprimer ce foyer', confirmDelete: 'Supprimer « {name} » et toutes ses données ? Cette action est définitive.',
  },
  settings: {
    title: 'Réglages', profile: 'Profil', language: 'Langue', logout: 'Se déconnecter', password: 'Changer le mot de passe', current: 'Mot de passe actuel', new: 'Nouveau mot de passe', phone: 'Vérifier ce téléphone', accounts: 'Comptes', inviteAccount: 'Inviter une personne',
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
    gate: 'Votre accès a expiré. Rechargez la page.', offline: 'Pas de connexion au serveur.', unknown: "Une erreur s'est produite.", invalid: 'Vérifiez les champs du formulaire.', signed_out: 'Votre session est terminée.', admin_only: 'Réservé aux administrateurs.', owner_only: 'Réservé aux responsables du foyer.',
    not_found: 'Introuvable.', wrong_credentials: 'E-mail ou mot de passe incorrect.', wrong_password: 'Mot de passe actuel incorrect.', wrong_setup_code: "Code d'installation incorrect.", too_many_attempts: "Trop d'essais. Réessayez dans 15 minutes.",
    account_disabled: 'Ce compte est désactivé.', email_taken: 'Un compte existe déjà avec cet e-mail.', last_owner: 'Nommez un autre responsable avant, ou supprimez le foyer.', invitation_invalid: "Cette invitation a expiré ou a déjà servi.",
    same_household: 'Un foyer ne peut pas être relié à lui-même.', already_joined: "C'est déjà fait.", not_yourself: 'Impossible sur votre propre compte.', oidc_failed: 'La connexion a échoué. Réessayez.', oidc_unreachable: 'Le service de connexion ne répond pas.', missing_header: 'Requête refusée.',
  },
}

const en: typeof fr = {
  nav: { week: 'Week', shopping: 'Shopping', recipes: 'Recipes', places: 'Places', household: 'Household', settings: 'Settings' },
  common: { save: 'Save', cancel: 'Cancel', delete: 'Delete', back: 'Back', name: 'Name', email: 'Email', password: 'Password', copy: 'Copy link', copied: 'Copied', loading: 'Loading…', retry: 'Try again', saved: 'Saved' },
  login: {
    tagline: 'What to eat, at home or out?', sso: 'Sign in with {name}', submit: 'Sign in',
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
    keep: 'Keep a copy', drop: 'Remove from my list', confirmDelete: 'Delete this recipe? Households you shared it with will no longer see it.', share: 'Share with', shareNone: 'First link another household from the Household tab.',
  },
  import: { link: 'Link to a recipe', button: 'Import', done: 'Recipe read. Check it before saving.' },
  fix: { quantity: 'Quantity', unit: 'Unit', food: 'Food', unknown: 'Choose a food from the list, or leave it empty.', help: 'Miam will remember this food for your next recipes. Leave it empty if the line is right as it is.' },
  cook: { step: 'Step {n} of {total}', previous: 'Previous', next: 'Next', finish: 'Done', start: 'Timer {time}', timer: 'Step {n}', done: 'Ready', stop: 'Stop', none: 'This recipe has no steps.' },
  units: { g: 'g', kg: 'kg', mg: 'mg', ml: 'ml', cl: 'cl', dl: 'dl', l: 'l', tbsp: 'tablespoon', tsp: 'teaspoon', piece: 'piece', slice: 'slice', clove: 'clove', pinch: 'pinch', packet: 'packet', can: 'can', jar: 'jar', carton: 'carton', bottle: 'bottle', glass: 'glass', cup: 'cup', bunch: 'bunch', sprig: 'sprig', leaf: 'leaf', handful: 'handful', knob: 'knob', cube: 'cube', bar: 'bar', stick: 'stick', roll: 'roll', ball: 'ball', head: 'head', ladle: 'ladle', drizzle: 'drizzle', drop: 'drop', capful: 'capful', zest: 'zest', cm: 'cm', oz: 'ounce', lb: 'pound', },
  photo: { add: 'Add a photo', change: 'Change the photo', remove: 'Remove' },
  kinds: { restaurant: 'Restaurant', fast_food: 'Fast food', cafe: 'Café', bar: 'Bar', ice_cream: 'Ice cream' },
  places: {
    title: 'Places', add: 'Add a place', empty: 'No places yet. Discover what is around you, or import your lists.', search: 'Name, town, cuisine or tag', noMatch: 'No place matches.', map: 'Map',
    to_try: 'To try', visited: 'Been there', favourite: 'Favourites', open: 'Open now', openNow: 'Open', closedNow: 'Closed', hoursUnknown: 'Hours unknown', hours: 'Hours for the next 7 days', hoursSource: 'From OpenStreetMap. Call if in doubt.',
    locate: 'Put it on the map', notOnMap: '{n} place is not on the map yet. | {n} places are not on the map yet.', call: 'Call', website: 'Website', google: 'Google Maps', source: 'Original link', phone: 'Phone', address: 'Address', cuisine: 'Cuisine', addCuisine: 'Add…',
    rating: 'Rating', status: 'State', isFavourite: 'Favourite place', tagsHint: 'terrace, birthday', find: 'Name of the place, or a map link', findHint: 'Le Petit Zinc Lyon, or https://…', lookUp: 'Search', byHand: 'Type it in', anAddress: 'Street address', nothingFound: 'Nothing found.',
    tapMap: 'Tap the map to place it.', moveMap: 'Tap the map to correct the position.', confirmDelete: 'Delete this place and all its visits?', shareHelp: 'The other household sees the rating and your notes, never your visits.',
  },
  visits: {
    title: 'Visits', add: 'Add a visit', date: 'Date', people: 'Who was there?', guests: 'Guests', guestsHint: 'Ana, Bo', with: 'With {names}', dishes: 'Dishes', dish: 'Dish', addDish: 'Add a dish', price: 'Price (€)', total: 'Total paid (€)', sum: 'Total: {sum}', confirmDelete: 'Delete this visit?',
  },
  discover: {
    title: 'Discover', aroundMe: 'Around me', orAddress: 'Or around', around: 'Around: {where}', aroundYou: 'Around your position', radius: 'Distance', kind: 'Type', all: 'All', vegetarian: 'Vegetarian', vegan: 'Vegan', count: 'No places. | {n} place. | {n} places.',
    partial: 'Places with that information missing are not shown.', keep: 'Keep', saved: 'Saved', source: 'Data:',
  },
  placeImport: {
    short: 'Import', title: 'Import my places', how: 'Where do I find these files?', google: 'Google: on takeout.google.com, choose “Saved” and “Maps (your places)”, then send the .zip file here.', mapstr: 'Mapstr: Profile, Settings, Export my data. Send both files you get by email together (CSV and GeoJSON).',
    files: 'Files', read: 'Read', near: 'Google lists do not hold positions. To find places better, first say where you are in', sure: 'Recognised', sureHelp: 'The name and position match a known place.', guessed: 'Found by name', guessedHelp: 'Check the town: another place may have the same name.',
    unknown: 'Not recognised', unknownHelp: 'Maybe not a restaurant, or a place we do not know. Tick those to keep.', noPosition: 'Position unknown', known: '{n} place already saved. | {n} places already saved.', all: 'Tick all', none: 'Untick all',
    status: 'Places without a state are', save: 'Import {n} place | Import {n} places', done: 'Added: {added}. Already there: {skipped}.',
  },
  amounts: { g: 'g', kg: 'kg', mg: 'mg', ml: 'ml', cl: 'cl', dl: 'dl', l: 'l', cm: 'cm', tbsp: 'tablespoon | tablespoons', tsp: 'teaspoon | teaspoons', piece: 'piece | pieces', slice: 'slice | slices', clove: 'clove | cloves', pinch: 'pinch | pinches', packet: 'packet | packets', can: 'can | cans', jar: 'jar | jars', carton: 'carton | cartons', bottle: 'bottle | bottles', glass: 'glass | glasses', cup: 'cup | cups', bunch: 'bunch | bunches', sprig: 'sprig | sprigs', leaf: 'leaf | leaves', handful: 'handful | handfuls', knob: 'knob | knobs', cube: 'cube | cubes', bar: 'bar | bars', stick: 'stick | sticks', roll: 'roll | rolls', ball: 'ball | balls', head: 'head | heads', ladle: 'ladle | ladles', drizzle: 'drizzle | drizzles', drop: 'drop | drops', capful: 'capful | capfuls', zest: 'zest | zests', oz: 'ounce | ounces', lb: 'pound | pounds' },
  aisles: { produce: 'Fruit and vegetables', bakery: 'Bakery', meat: 'Meat', fish: 'Fish', dairy: 'Chilled', grocery: 'Groceries', canned: 'Canned food', condiments: 'Oils and condiments', spices: 'Spices', baking: 'Flour, sugar and baking', drinks: 'Drinks', alcohol: 'Wine and spirits', other: 'Other', frozen: 'Frozen', home: 'Already at home', staples: 'You probably have these' },
  week: {
    title: 'Week', previous: 'Previous week', next: 'Next week', today: 'today', lunch: 'Lunch', dinner: 'Dinner', meal: 'Meal', add: 'Plan it', remove: 'Remove from the plan', leftoverOf: 'Leftovers: {title}', for: 'for {n}', out: 'eating out',
    kind: { recipe: 'Recipe', place: 'Place', leftover: 'Leftovers', text: 'Other' }, search: { recipe: 'Find a recipe', place: 'Find a place', leftover: 'Leftovers of what?', text: "Ana's house, picnic…" }, write: 'Write “{title}”',
    listFollows: 'Its ingredients are on the shopping list, which will follow your changes, except for what is already bought.',
  },
  shopping: {
    title: 'Shopping', add: 'Add to the list', hint: 'Milk, 6 eggs…', empty: 'The list is empty.', allDone: 'Everything is in the basket.', basket: 'In the basket', clear: 'Empty',
    fromPlan: 'Add the ingredients of {n} planned dish | Add the ingredients of {n} planned dishes', plan: 'Ingredients for the plan', until: 'Meals from today until', untick: 'Untick what you already have.', nothing: 'No planned dish to add until that date.', noIngredients: 'No ingredients written: {titles}.', save: 'Add {n} item | Add {n} items',
  },
  stock: {
    title: 'At home', add: 'Add to what is at home', empty: 'Nothing yet. What you tick while shopping lands here.', check: 'Still there?', soon: 'Eat soon', fridge: 'Fridge', freezer: 'Freezer', pantry: 'Cupboard',
    checkHelp: 'These dates have passed. If in doubt, above all for meat, fish and leftovers, do not eat it.', about: 'eat by about {date}', before: 'until {date}', passed: 'date passed: {date}', until: 'Until', place: 'Where?',
    finished: 'Finished', stillGood: 'Still good', gone: '{name}: removed.', buyAgain: 'Put on the list', undo: 'Undo', thawed: 'Thawed: do not freeze again.', ideas: 'To use them', uses: 'With {foods}', urgent: '{n} thing to eat soon or check | {n} things to eat soon or check',
  },
  cooked: {
    title: '{title}: cooked', button: 'Cooked it', ask: 'Cooked?', eaten: 'Eaten?', done: 'Done', leftovers: 'Portions left', fridge: 'Fridge (3 days)', finished: 'What is finished?', help: 'Miam suggests, correct it if needed.', left: 'about {amount} left',
  },
  sync: { offline: 'Offline.', waiting: '{n} change will be sent when the network is back. | {n} changes will be sent when the network is back.', refused: 'One change could not be saved: the recipe or place is probably gone.', loseChanges: 'Changes made offline have not been sent yet. Signing out erases them. Continue?' },
  household: {
    members: 'Members', owner: 'Owner', member: 'Member', you: 'you', makeOwner: 'Make owner', makeMember: 'Make member', remove: 'Remove', leave: 'Leave this household',
    confirmRemove: 'Remove {name} from the household?', confirmLeave: 'Leave this household? You will need a new invitation to come back.', inviteMember: 'Invite someone', links: 'Linked households',
    linksHelp: 'A linked household only sees the recipes you share with it.', noLinks: 'No linked household.', inviteLink: 'Link a household', unlink: 'Unlink', confirmUnlink: 'Unlink {name}? Everything shared between your two households will stop being shared.',
    pending: 'Pending invitations', pendingMember: 'New member', pendingLink: 'Household to link', expires: 'until {date}', revoke: 'Cancel', inviteReady: 'Send this link. It works once, for 7 days.',
    rename: 'Rename', switch: 'Switch household', another: 'Create another household', delete: 'Delete this household', confirmDelete: 'Delete “{name}” and all its data? This cannot be undone.',
  },
  settings: {
    title: 'Settings', profile: 'Profile', language: 'Language', logout: 'Sign out', password: 'Change password', current: 'Current password', new: 'New password', phone: 'Check this phone', accounts: 'Accounts', inviteAccount: 'Invite a person',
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
    gate: 'Your access has expired. Reload the page.', offline: 'Cannot reach the server.', unknown: 'Something went wrong.', invalid: 'Check the form fields.', signed_out: 'Your session has ended.', admin_only: 'Administrators only.', owner_only: 'Household owners only.',
    not_found: 'Not found.', wrong_credentials: 'Wrong email or password.', wrong_password: 'Wrong current password.', wrong_setup_code: 'Wrong setup code.', too_many_attempts: 'Too many attempts. Try again in 15 minutes.',
    account_disabled: 'This account is disabled.', email_taken: 'An account already uses this email.', last_owner: 'Name another owner first, or delete the household.', invitation_invalid: 'This invitation has expired or was already used.',
    same_household: 'A household cannot be linked to itself.', already_joined: 'Already done.', not_yourself: 'Not possible on your own account.', oidc_failed: 'Sign-in failed. Try again.', oidc_unreachable: 'The sign-in service is not responding.', missing_header: 'Request refused.',
  },
}

export type Language = 'fr' | 'en'
const dates = { long: { day: 'numeric', month: 'long', year: 'numeric' }, weekday: { weekday: 'long', day: 'numeric' }, short: { day: 'numeric', month: 'short' } } as const
const numbers = { money: { style: 'currency', currency: 'EUR' } } as const
export const i18n = createI18n({ legacy: false, locale: navigator.language.startsWith('fr') ? 'fr' : 'en', fallbackLocale: 'en', messages: { fr, en },
  datetimeFormats: { fr: dates, en: dates }, numberFormats: { fr: numbers, en: numbers },
})

export function setLanguage(language: Language) {
  i18n.global.locale.value = language
  document.documentElement.lang = language
}
setLanguage(i18n.global.locale.value as Language)
