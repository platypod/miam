import { i18n } from './i18n'

// OpenStreetMap's own words. Those not listed are shown as they are.
const names: Record<string, [string, string]> = {
  pizza: ['Pizza', 'Pizza'], french: ['Française', 'French'], regional: ['Régionale', 'Regional'], burger: ['Burger', 'Burger'], italian: ['Italienne', 'Italian'],
  kebab: ['Kebab', 'Kebab'], sandwich: ['Sandwich', 'Sandwich'], asian: ['Asiatique', 'Asian'], crepe: ['Crêpes', 'Crêpes'], japanese: ['Japonaise', 'Japanese'],
  sushi: ['Sushi', 'Sushi'], chinese: ['Chinoise', 'Chinese'], indian: ['Indienne', 'Indian'], thai: ['Thaïlandaise', 'Thai'], vietnamese: ['Vietnamienne', 'Vietnamese'],
  korean: ['Coréenne', 'Korean'], lebanese: ['Libanaise', 'Lebanese'], turkish: ['Turque', 'Turkish'], moroccan: ['Marocaine', 'Moroccan'], african: ['Africaine', 'African'],
  mexican: ['Mexicaine', 'Mexican'], tacos: ['Tacos', 'Tacos'], american: ['Américaine', 'American'], spanish: ['Espagnole', 'Spanish'], tapas: ['Tapas', 'Tapas'],
  portuguese: ['Portugaise', 'Portuguese'], greek: ['Grecque', 'Greek'], mediterranean: ['Méditerranéenne', 'Mediterranean'], seafood: ['Fruits de mer', 'Seafood'], fish: ['Poisson', 'Fish'],
  steak_house: ['Viandes grillées', 'Steak house'], grill: ['Grillades', 'Grill'], salad: ['Salades', 'Salads'], tea: ['Thé', 'Tea'], coffee_shop: ['Coffee shop', 'Coffee shop'], ice_cream: ['Glaces', 'Ice cream'],
}
/** Offered as filters. */
export const COMMON = Object.keys(names)
export const cuisineName = (c: string) => names[c]?.[i18n.global.locale.value === 'fr' ? 0 : 1] ?? c.replaceAll('_', ' ')
