import { plain, searchWords } from './plain.ts'

/** Common things to buy, for a list that has no past yet: French, English, food in foods.csv. */
const COMMON: [string, string, string][] = [
  ['12 œufs', '12 eggs', 'oeuf'], ['2 filets de poulet', '2 chicken breasts', 'poulet'], ['1 l de lait', '1 l of milk', 'lait'], ['1 baguette', '1 baguette', 'pain'],
  ['250 g de beurre', '250 g of butter', 'beurre'], ['1 kg de pommes de terre', '1 kg of potatoes', 'pomme-de-terre'], ['4 tomates', '4 tomatoes', 'tomate'], ['6 bananes', '6 bananas', 'banane'],
  ['500 g de pâtes', '500 g of pasta', 'pates'], ['4 yaourts nature', '4 plain yogurts', 'yaourt'], ['1 kg de pommes', '1 kg of apples', 'pomme'], ['1 salade', '1 lettuce', 'salade'],
  ['3 oignons', '3 onions', 'oignon'], ['1 tête d’ail', '1 head of garlic', 'ail'], ['500 g de carottes', '500 g of carrots', 'carotte'], ['3 courgettes', '3 zucchini', 'courgette'],
  ['200 g de fromage râpé', '200 g of grated cheese', 'fromage-rape'], ['1 kg de riz', '1 kg of rice', 'riz'], ['4 tranches de jambon', '4 slices of ham', 'jambon'], ['300 g de bœuf haché', '300 g of minced beef', 'boeuf-hache'],
  ['2 pavés de saumon', '2 salmon fillets', 'saumon'], ['20 cl de crème fraîche', '20 cl of cream', 'creme-fraiche'], ['1 paquet de café', '1 pack of coffee', 'cafe'], ['3 citrons', '3 lemons', 'citron'],
  ['1 kg d’oranges', '1 kg of oranges', 'orange'], ['3 poivrons', '3 bell peppers', 'poivron'], ['250 g de champignons', '250 g of mushrooms', 'champignon'], ['1 camembert', '1 camembert', 'camembert'],
  ['1 bouteille d’huile d’olive', '1 bottle of olive oil', 'huile-d-olive'], ['1 kg de farine', '1 kg of flour', 'farine'], ['1 kg de sucre', '1 kg of sugar', 'sucre'], ['2 boîtes de thon', '2 cans of tuna', 'thon'],
  ['2 boîtes de tomates pelées', '2 cans of peeled tomatoes', 'tomate-en-conserve'], ['1 boîte de pois chiches', '1 can of chickpeas', 'pois-chiche'], ['1 pain de mie', '1 sandwich loaf', 'pain-de-mie'], ['1 pot de confiture', '1 jar of jam', 'confiture'],
  ['1 tablette de chocolat', '1 bar of chocolate', 'chocolat-noir'], ['1 pizza surgelée', '1 frozen pizza', ''], ['Eau minérale', 'Mineral water', 'eau'], ['Jus d’orange', 'Orange juice', ''],
  ['Papier toilette', 'Toilet paper', ''], ['Essuie-tout', 'Kitchen roll', ''], ['Liquide vaisselle', 'Washing-up liquid', ''], ['Lessive', 'Laundry detergent', ''], ['Sacs poubelle', 'Bin bags', ''], ['Éponges', 'Sponges', ''],
]
export const staples = (french: boolean) => COMMON.map(([fr, en, food]) => ({ name: french ? fr : en, food: food || null }))
export const STAPLE_FOODS = COMMON.map((c) => c[2]).filter(Boolean)

/** Those not on the list yet, and matching what is being typed. */
export function suggested<T extends { name: string; food: string | null }>(all: T[], listed: { name: string; food: string | null }[], typed: string): T[] {
  const foods = new Set(listed.map((i) => i.food).filter(Boolean))
  const names = new Set(listed.map((i) => plain(i.name)))
  const words = searchWords(typed)
  return all.filter((s) => !(s.food && foods.has(s.food)) && !names.has(plain(s.name)) && words.every((w) => plain(s.name).includes(w)))
}
