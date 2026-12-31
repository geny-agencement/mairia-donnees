# Données de Mairia

Infos publiques des communes des Yvelines et d'Eure-et-Loir, pour l'appli Mairia. La page ou le document d'origine fait foi.

| Fichiers | Contenu | Mise à jour |
|---|---|---|
| `v1/index.json` | Liste des communes | Lundi |
| `v1/c/<code>.json` | Fiche : mairie, écoles, hameaux, liens et documents, PLU | Lundi |
| `v1/actus/<code>.json` | Titres d'actualités relevés sur le site de la commune | Chaque jour |
| `v1/evenements/<zone>.json` | Événements, par carré de 0,5° × 0,3° | Chaque jour |
| `v1/commerces/<zone>.json` | Commerces et artisans | Chaque semaine |
| `v1/sante/<zone>.json` | Professionnels de santé (Assurance maladie) et hôpitaux (FINESS) | Mardi |
| `sources/retraits.json` | Professionnels de santé ayant demandé leur retrait | À la main |
| `sources/artisans.json` | Artisans de la base Sirene, versés dans les commerces | Le 5 du mois |
| `sources/ajouts.json` | Ajouts à la main, à la demande des intéressés (`c` : code de la commune) | Le lendemain |
| `v1/poste.json` | Bureaux de poste, agences et relais, avec horaires (La Poste, ODbL) | Lundi et jeudi |
| `v1/relais.json` | Consignes et relais colis recensés dans OpenStreetMap (liste partielle) | Lundi et jeudi |
| `sources/agendas.json` | Sites de salles, musées, médiathèques, offices de tourisme et intercommunalités lus chaque jour | Chaque semaine |
| `sources/etablissements.json` | Commerces de proximité (Sirene) | Chaque mois |
| `sources/couverture.json` | Nombre d'événements et de sites lus chaque jour | Chaque jour |
| `v1/associations/<code>.json` | Associations déclarées (RNA) et citées par les mairies, sans adresse | Chaque semaine |
| `v1/randos.json`, `v1/randos/<id>.json` | Randonnées et lieux de promenade ; tracés et étapes. OpenStreetMap (ces deux fichiers sont donc sous licence ODbL), DATAtourisme, Département d'Eure-et-Loir, altitudes IGN | Chaque semaine |
| `v1/visiter.json` | Lieux à visiter, classés par lectures de leur page Wikipédia sur douze mois. Wikidata (CC0), statistiques Wikimédia (CC0), DATAtourisme (Licence Ouverte) | Chaque mois |
| `sources/calendriers-fetes.json` | Lotos, brocantes et fêtes lus dans les calendriers, bulletins et affiches en image (Tesseract) des mairies ; repris dans `v1/evenements` | Chaque semaine |
| `v1/loisirs.json` | Piscines, baignades, nautisme, parcs. Data ES (ministère des Sports), eaux de baignade (ministère de la Santé), DATAtourisme, OpenStreetMap (ODbL) | Chaque semaine |
| `v1/demarches.json` | Démarches officielles, à la main ; liens contrôlés chaque jour | À la main |
| `v1/version.json` | Dernière version de l'appli, pour l'alerte de mise à jour | À chaque version |
| `sources/calendriers.json` | Calendriers recopiés à la main depuis une affiche officielle | À la main |
| `v1/collectes/<code>.json` | Ramassages : dates officielles et source, ou seulement le lien du collecteur | Mercredi |
| `v1/cadastre/<code>.json`, `v1/permis/<code>.json` | Parcelles par adresse, autorisations d'urbanisme | Le 5 du mois |

`infos.json` est l'état complet du robot. `commerces.json`, à la racine, ne sert qu'aux versions 13 et 14 de l'appli.
Pour ajouter un département : `zone.json`, puis lancer « Fiches des communes », « Cadastre et permis », « Infos du jour » et « Calendriers de ramassage » dans **Actions**. `scripts/controler.mjs` bloque l'enregistrement si une collecte est anormale.

Le robot respecte `robots.txt` et attend entre deux pages. Des sites, il ne garde que titres, dates, lieux et liens, sans avis d'état civil.
Une commune ne veut plus être lue, ou une information est fausse ? Ouvrez une demande dans l'onglet **Issues**.

Sources : sites des communes ; geo.api.gouv.fr, annuaire de Service-public, Répertoire national des élus, annuaire de l'éducation, Base Adresse Nationale, cadastre (DGFiP, Etalab), Géoportail de l'urbanisme, Sitadel (SDES), IGN, sous Licence Ouverte ; ramassages : calendriers publiés par les syndicats et intercommunalités, dont le nom et le lien figurent dans chaque fichier ; artisans : base Sirene (Insee) et RGE (ADEME), [Agence Bio](https://www.agencebio.org), [DATAtourisme](https://www.datatourisme.fr), sous Licence Ouverte ; [OpenAgenda](https://openagenda.com) ; © les contributeurs d'[OpenStreetMap](https://www.openstreetmap.org/copyright), sous licence [ODbL](https://opendatacommons.org/licenses/odbl/) pour les commerces.

« Veille des robots » passe chaque matin : données trop vieilles ou robot en échec, elle ouvre un ticket et le ferme quand tout est rentré dans l'ordre. `scripts/echantillon.py [graine]` compare 30 communes tirées au sort aux sources officielles.

## Déchetteries

`sources/decheteries.json` : horaires relevés à la main sur les pages des gestionnaires (« vu » : date du relevé), position d'OpenStreetMap, et réseau de chaque commune déduit de son collecteur. « Déchetteries » relit deux fois par semaine les pages qui acceptent les robots ; si une page change, l'appli dit de vérifier et la veille ouvre un ticket. SITREVA, Chartres Métropole, Grand Paris Seine et Oise, Versailles Grand Parc et le SICTOM BBI ne se lisent qu'à la main : rappel tous les 120 jours.

## Cinémas

`v1/cinemas.json` : lieux d'OpenStreetMap corrigés par `sources/cinemas.json`, films et séances lus deux fois par jour sur les sites des cinémas eux-mêmes (`scripts/cinemas.py`, un lecteur par site). Rien n'est repris d'AlloCiné ni de TicketingCiné, dont les conditions l'interdisent : pour les autres salles, seulement un lien vers leur programme.

## Site web

`site/` contient l'appli compilée et le générateur des pages, produits par le dépôt de l'appli. `site.yml` refait les pages deux fois par jour et les met en ligne si GitHub Pages est activé (source : GitHub Actions).
