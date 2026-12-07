# Portugal bootstrap sources

Contents: [Sources](#sources), [Spelling habits](#spelling-habits).

Portals and spelling habits for the first search pass when the person card points to Portugal. Recheck current access rules, login requirements and catalogue scope at use time. This file does not claim verified year-by-year coverage; a machine-readable country registry has not landed yet. For custodians and official archive directories, use genealogy-repository-discovery and its Portugal seed.

Each source entry uses the field names from the research-planner source registry: `id`, `name`, `url`, `record_types`, `access.route`, `access.cost`, `query.method`, `query.how`.

## Sources

### PT-INDEXED-FS

- id: PT-INDEXED-FS
- name: FamilySearch historical records and catalogue
- url: https://www.familysearch.org/
- record_types: baptism, birth, marriage, death, burial, census, other
- access.route: online_index
- access.cost: account
- query.method: index_search
- query.how: Search each name variant with place and date filters. Open the person and follow linked parents, spouses and children one or two generations. Check the catalogue for unindexed parish film. The site often needs a signed-in browser; do not invent a result when access is blocked.

### PT-DIGITARQ

- id: PT-DIGITARQ
- name: Digitarq
- url: https://digitarq.arquivos.pt/
- record_types: baptism, marriage, burial, birth, death, other
- access.route: online_images
- access.cost: free
- query.method: catalogue_search
- query.how: Search by person or parish, then open the fonds, series and volume. Confirm the actual custodian on each description. Some images are online; others need a request or an onsite visit. Use this for parish and civil scans and for related notarial or court catalogues held in the network.

### PT-AUC

- id: PT-AUC
- name: Arquivo da Universidade de Coimbra
- url: https://www.uc.pt/auc/
- record_types: marriage, other
- access.route: online_index
- access.cost: free
- query.method: catalogue_search
- query.how: Follow the institution's current search route for diocesan processes, marriage dispensations, habilitações de genere and related court or university records. Search results may render only in a browser. Confirm whether the person's diocese actually falls under this archive before treating a gap as coverage.

### PT-NEWSPAPERS

- id: PT-NEWSPAPERS
- name: Portuguese and Brazilian digital newspaper libraries
- url: https://bndigital.bnportugal.gov.pt/
- record_types: newspaper
- access.route: online_images
- access.cost: free
- query.method: index_search
- query.how: Search name variants in collections that cover the card's place and adult years, including the National Library's digital library and, where reachable, the Lisbon municipal digital newspaper library and the Brazilian national newspaper library. Access from outside the host country may be blocked. A hit in the wrong region is not a match.

### PT-PRINTED

- id: PT-PRINTED
- name: Printed genealogies and local monographs
- url: https://bndigital.bnportugal.gov.pt/
- record_types: other
- access.route: online_images
- access.cost: free
- query.method: catalogue_search
- query.how: Search surname plus place in the National Library catalogues and in other printed or digitised genealogies, parish monographs and clergy lists. Cite the compilation as a guide and look for the underlying record. Do not treat a compiled pedigree as a source.

### PT-ENCYCLOPEDIAS

- id: PT-ENCYCLOPEDIAS
- name: Wikipedia and Wikidata
- url: https://www.wikidata.org/
- record_types: other
- access.route: online_index
- access.cost: free
- query.method: index_search
- query.how: Search surname plus parish or municipality. A notable person from the same place with the same surname is a kin lead, not a match. Follow citations to the works they name.

### PT-USER-TREES

- id: PT-USER-TREES
- name: Collaborative and commercial user trees
- url: https://www.wikitree.com/
- record_types: other
- access.route: online_index
- access.cost: account
- query.method: index_search
- query.how: Make one pass over major collaborative trees (and commercial trees only when access is already authorized). Treat every unsourced claim as a lead. Never cite a user tree as the evidence for a fact.

### PT-MILITARY

- id: PT-MILITARY
- name: Portuguese military archives
- url: https://arquivos.dglab.gov.pt/
- record_types: military
- access.route: catalogue_only
- access.cost: free
- query.method: catalogue_search
- query.how: Establish the likely service branch and period from the card, then discover that service's archive through official institutional pages (including the historical military archive and the army general archive when relevant). Recenseamento or recruitment records may exist for men around age 20. A national catalogue search alone is not coverage of all military sources.

### PT-EMIGRATION

- id: PT-EMIGRATION
- name: Passports and emigration lists
- url: https://www.remessas.cepese.pt/
- record_types: migration
- access.route: online_index
- access.cost: free
- query.method: index_search
- query.how: Search passport and Governo Civil records in the relevant district archive catalogue, plus compiled remittance or emigration indexes such as CEPESE when the card suggests a departure. Check destination-country arrival lists when a destination is known. Skip this type when there is no migration clue.

### PT-CEMETERIES

- id: PT-CEMETERIES
- name: Cemetery and obituary indexes
- url: https://www.findagrave.com/
- record_types: death, burial, newspaper
- access.route: online_index
- access.cost: free
- query.method: index_search
- query.how: Search the burial place on the card in cemetery indexes and in newspaper obituaries. Some cemetery sites need a browser. A same-name burial in another place is a lead only with a date or family link.

### PT-GAZETTEERS

- id: PT-GAZETTEERS
- name: Gazetteers and historical place lists
- url: https://www.geonames.org/
- record_types: other
- access.route: online_index
- access.cost: free
- query.method: index_search
- query.how: Distinguish same-name parishes and lugares, and note the historical municipality, district and diocese. Use official administrative lists and historical maps alongside a general gazetteer. This confirms the place on the card; it is not a person search.

## Spelling habits

Reuse the skill's core variant rules, and add these Portuguese habits when building the list:

- ph/f and flourishes on h (Phellana for Helena), th/t (Thereza for Teresa), y/i (Ygnacio for Inácio), z/s (Joze for José), and ç/ss.
- Doubled letters are common in older spellings (Hellena, Anna, Mattos).
- Particles come and go: de, da, do, d', e. Search with and without them.
- Women's names may use a first name plus a devotional name (da Conceição, de Jesus) or a place name; the surname may be missing or a feminine form (Coelha for Coelho).
- Period abbreviations: Ma (Maria), Ant.o (António), Joaq.m (Joaquim), Fran.co (Francisco), Mel (Manuel).
- Accent-free OCR forms (Conceicao, Jose, Antonio) and historical pairs such as baptismo/batismo. Do not silently replace the name as read on the card.
