---
name: genealogy-new-person-bootstrap
description: "Use when genealogy-mode or the user needs a first search pass for a newly added person: person card, name variants, ordered sources and stop rules. Not for planning the whole tree or evaluating proof."
license: MIT
compatibility: "Network access to search catalogues, indexes and other public sources."
metadata:
  author: Rodrigo Braz
disable-model-invocation: true
---

# First Search Pass for a New Person

Read the [shared research contract](../genealogy-mode/references/shared-contract.md) and [data model](../genealogy-mode/references/data-model.md) before writing case state. Resolve sibling skills by their declared names if the host uses different folder names. This suite assumes the coordinator is installed alongside its workflow skills. Read only additional references relevant to this task. Those files point on to the coordinator's [GPS policy](../genealogy-mode/references/gps-policy.md), [easy-use rules](../genealogy-mode/references/easy-use.md), [revisions and projections](../genealogy-mode/references/revisions-and-projections.md) and [host adapter contract](../genealogy-mode/references/host-adapter.md); read them when the task touches them.

This skill is the opening sweep for one newly added person. It does not replace research-planner, source-discovery or proof-evaluation. Country-specific portals and spelling habits live in a per-country reference, starting with [Portugal](references/portugal.md). Keep this file generic.

## Inputs

A newly added person; whatever is already known about them; the active question; any existing search log; authorized scope and access limits.

## Procedure

1. Write a person card before any search. Record the name as read, approximate dates, place, spouse, parents, occupation, and the source for each fact. Leave unknown fields unknown. Every later hit is checked against this card, which is updated only when a match (step 5) adds a sourced fact.
2. Generate name variants once from the name as read and reuse that list in every search. Include ph/f, th/t, y/i, z/s, doubled letters, dropped or added particles, period abbreviations, and accent-free forms for OCR search. Add country-specific habits from the matching reference. Do not change the recorded name on the card; variants are a search list.
3. If the card names a country that has a reference in this skill, load it for portals, access notes and extra spelling habits. The ordered source types below stay the same for every country.
4. Work the following source types in order. Apply each stop rule. Do not skip a type without logging why (out of scope, no access, or no clue that it could apply). Use the country reference to pick the actual catalogues or sites.

    1. **Indexed record databases.** Search each variant with place and date filters, then follow linked parents, spouses and children one or two generations. Stop when those variant searches and close-link follows are done, and any unindexed catalogue hits are queued or logged. Do not keep paging unrelated surnames.
    2. **Parish and civil scans.** Identify the volumes that cover the card's place and date window, with a modest margin, and search or queue them. Stop when that window is covered or the missing years are logged. Do not browse every book in the wider district.
    3. **Diocesan and court processes.** Search the relevant diocese or court by the person's and couple's names for the period (dispensations, marriage processes, diligences). Stop after that search, or after logging a blocker if the catalogue is inaccessible. Do not read unrelated litigation.
    4. **Newspapers.** Search name variants in papers that cover the card's place and adult years. Stop after that local window. A same-name hit in another region is a lead only if something else links it. Do not read every mention of a common surname nationwide.
    5. **Printed genealogies.** Search surname plus place, and any compiled works for the locality. Stop after those checks. Cite the compilation as a guide, not as the underlying record.
    6. **Encyclopedias.** Search surname plus place in general and local encyclopedias. Stop after that search. A notable person from the same place with the same surname is a kin lead, not a match.
    7. **User trees** as leads only. Check major collaborative trees once. Stop after that pass. Never treat a user tree as a source; log unsourced claims as leads.
    8. **Military.** Search the expected service-age window in the relevant service's archives or indexes when the card gives a service clue or the person would have been eligible to serve. Stop after that window, or after handing an unknown custodian to repository-discovery. Skip this type when there is no service clue and the person would not have been of service age, and log that. Do not skip solely because of sex.
    9. **Emigration.** Search passports, departures or arrivals for the card's place and migration window. Stop after that window. Skip this type when there is no migration clue, and log that.
    10. **Cemeteries.** Search the burial place on the card and any cemetery or obituary indexes for that place. Stop after that place. A same-name burial elsewhere is a lead only with a place or date link.
    11. **Gazetteers.** Confirm the card's place against same-name localities and note historical jurisdictions. Stop once the place is distinguished and the jurisdictions are recorded. This confirms the place; it is not a person search.

5. Match rule: a hit is a match only when dates and places both line up with the card (a relative's name is useful supporting context, not a substitute). Everything else is a logged lead: say why it might fit and what would prove it. A namesake in another place is not a lead unless something else links it. Do not add a person to the tree, or treat a fact as established, on a lead alone.
6. Record every source tried, including "nothing found". For each entry note the source type, the actual catalogue or work, the query or volume, the date consulted, and the case-ledger outcome (`found`, `no_match`, `partial`, `inaccessible`, `technical_failure` or `not_attempted`). Keep match versus lead as a separate classification on a `found` hit; write "nothing found" as `no_match`. Add a citation when something was seen. Transcribe literally; mark uncertain readings [?] and inferences as inferences.
7. After the sweep, hand remaining discriminating work to research-planner. Hand volumes to fetch to record-acquisition, missing custodians to repository-discovery, and namesake problems to identity-resolution. Do not evaluate proof here.

## Output contract

Updated person card; the reused name-variant list; a search log covering every source type tried, including nothing found; matches and leads kept distinct; next handoffs.

Use the shared handoff envelope: case/question IDs, status, artifacts and evidence IDs, findings, uncertainties, actions actually performed, next actions and blockers. Store observations before conclusions; preserve field-level uncertainty.

## Quality gates and failure handling

Do not invent a record, URL or reference number. User trees and compiled genealogies are leads or guides, not substitutes for the underlying record. A hit that fails the match rule is not a match. An unfinished type is a logged gap, not implicit coverage.

If a required capability is unavailable, record what was and was not done, use a documented available fallback, and return a specific handoff. Never simulate a successful external action or fabricate a source, citation, tool result or reviewer report.

## Tools and dependencies

Web and archive search; catalogues and indexes; the case and search ledger; the per-country reference for portals and spelling habits.

## Handoffs

Record-acquisition fetches identified volumes; repository-discovery resolves unknown custodians; source-discovery locates collections when a type needs a deeper catalogue search; research-planner takes over when the opening sweep is done or a stop rule leaves an open question; identity-resolution handles namesakes.

## Example

All people and places below are fictional training material.

Person card, before any search: name as read Thereza Nevoeiro; approximate dates born about 1844, married about 1866; place the made-up parish of Nossa Senhora do Exemplo; spouse Joaquim das Sete Fontes; parents unknown; occupation weaver, from a synthetic 1878 civil extract labelled fixture only; source for each fact recorded on the card.

Name variants, built once: Thereza, Theresa, Teresa, Tereza (th/t, z/s); Ther.a as a period abbreviation; Teresa as the accent-free OCR form; particles da or de Nevoeiro if they appear. Reuse this list in every search.

An indexed baptism for Thereza Nevoeiro in 1844 in that same fictional parish is a match on dates and places and is queued for acquisition; it is not yet a conclusion about parentage. A Teresa Nevoeiro who married in 1866 in a different district is a logged lead, not a match, because the place does not line up. A user-tree profile with the same names and no sources is a lead only. If the newspaper index returns nothing for the local window, log `no_match` ("nothing found") and move on.

## Bundled resources

- [Portugal sources and spelling habits](references/portugal.md)
