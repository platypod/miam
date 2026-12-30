# Reference data

| File | Holds | From |
|---|---|---|
| `foods.csv` | the foods Miam knows, their aisle and synonyms | ours |
| `contents.csv` | allergens and diets | ours |
| `keeping.csv` | how long food keeps | see "At home" in the main README |
| `nutrition.csv` | values for 100 g, and the usual weight of one piece | Ciqual 2020; weights are ours |
| `seasons.csv` | months of harvest or storage in France | Impact CO2, ADEME |

**Nutrition.** Anses. 2020. Ciqual French food composition table, version 2020,
[published on data.gouv.fr](https://www.data.gouv.fr/datasets/table-de-composition-nutritionnelle-des-aliments-ciqual-2020)
under the Licence Ouverte (Etalab). The `ciqual` column is the code of the food chosen. Changes:
values rounded, "traces" and "less than" counted as zero, and energy computed (4, 4, 9, 2
for fibre, 7 for alcohol) for foods where the table gives none. An empty line means no good match:
Miam then says "not counted". `, cuit` and `, sec` are the cooked or tinned, and the dry, version of a food.

**Seasons.** From [Impact CO2](https://github.com/incubateur-ademe/impactco2), reused under this
licence:

> MIT License
>
> Copyright (c) 2022 Datagir
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.
