# 0051. Pregnant women are spelled `_PREGNANT_WOMEN` everywhere

Date: 2026-12-03
Status: Accepted

## Context

`snt_dhis2_incidence` can compute incidence for one population group. It maps the operator's choice
to a suffix and uses that suffix twice: for the routine indicator columns (`SUSP_{SEL}`,
`TEST_{SEL}`, `CONF_{SEL}`, `PRES_{SEL}`) and for the population column (`POP_{SEL}`).

For pregnant women the config used two spellings: `*_PREGNANT_WOMAN` (singular) for the
indicators, `POP_PREGNANT_WOMEN` (plural) for the population, which every population producer
writes. The pipeline mapped "Pregnant Women" to `PREGNANT_WOMAN`, so it looked for
`POP_PREGNANT_WOMAN` and stopped. The selection failed in every country. The config editor's rule 3
kept the mismatch on purpose, and the question of one spelling was left to the SNT team.

Options weighed:

- **Keep both spellings and map the population column in code.** It fixes the run with no config
  change, but leaves one group spelled two ways, a rule that tells authors to keep it so, and a
  special case for every future group.
- **Use the singular everywhere.** Rejected: `POP_PREGNANT_WOMEN` is written by every population
  producer (DHIS2 formatting, the transformation, the user-provided upload) and shown by two SNT
  Explorer layers; the singular indicator keys appear in fewer places.

## Decision

1. **The suffix is `PREGNANT_WOMEN`, the same on indicators and population.** Four indicator keys
   are renamed; `POP_PREGNANT_WOMEN` does not change:

   | Old key | New key |
   |---|---|
   | `SUSP_PREGNANT_WOMAN` | `SUSP_PREGNANT_WOMEN` |
   | `TEST_PREGNANT_WOMAN` | `TEST_PREGNANT_WOMEN` |
   | `CONF_PREGNANT_WOMAN` | `CONF_PREGNANT_WOMEN` |
   | `PRES_PREGNANT_WOMAN` | `PRES_PREGNANT_WOMEN` |

2. The skeleton, the conformance fixtures, the config editor and `snt_dhis2_incidence` change
   together. `snt_lib`'s `validate_config()` does not name these keys, so no new `snt_lib` release.
3. `select_population_column()` keeps an explicit map from group suffix to population column, so an
   unknown group stops with `[ERROR]` instead of a missing column. A group whose columns are missing
   stops the run; nothing falls back to the total population.
4. The config editor emits the plural only (its rule 3, reversed) and reads a draft's old singular
   keys back under the new names.
5. **Country-specific keys and notebooks are out of scope.** NER's `MALADM_ / MALDTH_ / MALSIMP_ /
   MALTREAT_PREGNANT_WOMAN` and its incidence variant notebook are not changed
   (VAR-3, since closed: the variant was removed).

## Consequences

- "Pregnant Women" works wherever the config has the plural keys and the population has
  `POP_PREGNANT_WOMEN`.
- **A config written before this change, and routine data extracted with it, still has the singular
  keys.** "Pregnant Women" then stops at the indicator step. Rename the four keys, then re-run the
  DHIS2 chain from `snt_dhis2_extract` so the routine columns carry the new names. Under-5 and runs
  without a group are not affected.
- Done before `v1.0.0`, so no installed `v1.x` config needs a migration step.
- The report's figure files for this group are named `…_PREGNANT_WOMEN.png`.
- Not verified in a workspace yet: only Niger's configuration carries these indicators, and Niger
  runs its own variant.

Source: ticket SNT25-724 (backlog items PIPE-5 and DOM-15, deleted with this ADR).
