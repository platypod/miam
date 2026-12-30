import { createI18n } from 'vue-i18n'

const fr = {
  nav: { recipes: 'Recettes', household: 'Foyer', settings: 'Réglages' },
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
  share: { title: 'Lien reçu', none: "Aucun lien trouvé dans ce partage.", create: 'Créer une recette' },
  errors: {
    import_unreachable: "Impossible d'ouvrir cette page. Vérifiez le lien, ou saisissez la recette.", import_no_recipe: "Aucune recette trouvée sur cette page. Vous pouvez la saisir.", too_many_imports: "Trop d'imports. Réessayez dans une heure.",
    gate: 'Votre accès a expiré. Rechargez la page.', offline: 'Pas de connexion au serveur.', unknown: "Une erreur s'est produite.", invalid: 'Vérifiez les champs du formulaire.', signed_out: 'Votre session est terminée.', admin_only: 'Réservé aux administrateurs.', owner_only: 'Réservé aux responsables du foyer.',
    not_found: 'Introuvable.', wrong_credentials: 'E-mail ou mot de passe incorrect.', wrong_password: 'Mot de passe actuel incorrect.', wrong_setup_code: "Code d'installation incorrect.", too_many_attempts: "Trop d'essais. Réessayez dans 15 minutes.",
    account_disabled: 'Ce compte est désactivé.', email_taken: 'Un compte existe déjà avec cet e-mail.', last_owner: 'Nommez un autre responsable avant, ou supprimez le foyer.', invitation_invalid: "Cette invitation a expiré ou a déjà servi.",
    same_household: 'Un foyer ne peut pas être relié à lui-même.', already_joined: "C'est déjà fait.", not_yourself: 'Impossible sur votre propre compte.', oidc_failed: 'La connexion a échoué. Réessayez.', oidc_unreachable: 'Le service de connexion ne répond pas.', missing_header: 'Requête refusée.',
  },
}

const en: typeof fr = {
  nav: { recipes: 'Recipes', household: 'Household', settings: 'Settings' },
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
  share: { title: 'Link received', none: 'No link found in what was shared.', create: 'Create a recipe' },
  errors: {
    import_unreachable: 'Cannot open this page. Check the link, or type the recipe.', import_no_recipe: 'No recipe found on this page. You can type it.', too_many_imports: 'Too many imports. Try again in an hour.',
    gate: 'Your access has expired. Reload the page.', offline: 'Cannot reach the server.', unknown: 'Something went wrong.', invalid: 'Check the form fields.', signed_out: 'Your session has ended.', admin_only: 'Administrators only.', owner_only: 'Household owners only.',
    not_found: 'Not found.', wrong_credentials: 'Wrong email or password.', wrong_password: 'Wrong current password.', wrong_setup_code: 'Wrong setup code.', too_many_attempts: 'Too many attempts. Try again in 15 minutes.',
    account_disabled: 'This account is disabled.', email_taken: 'An account already uses this email.', last_owner: 'Name another owner first, or delete the household.', invitation_invalid: 'This invitation has expired or was already used.',
    same_household: 'A household cannot be linked to itself.', already_joined: 'Already done.', not_yourself: 'Not possible on your own account.', oidc_failed: 'Sign-in failed. Try again.', oidc_unreachable: 'The sign-in service is not responding.', missing_header: 'Request refused.',
  },
}

export type Language = 'fr' | 'en'
export const i18n = createI18n({ legacy: false, locale: navigator.language.startsWith('fr') ? 'fr' : 'en', fallbackLocale: 'en', messages: { fr, en } })

export function setLanguage(language: Language) {
  i18n.global.locale.value = language
  document.documentElement.lang = language
}
setLanguage(i18n.global.locale.value as Language)
