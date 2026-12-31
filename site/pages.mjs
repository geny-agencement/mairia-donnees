// \0rolldown/runtime.js
var __commonJSMin = (cb, mod) => () => (mod || (cb((mod = { exports: {} }).exports, mod, mod.exports), cb = null), mod.exports);
// src/dates.ts
var JOUR = 864e5;
var versMs = (d) => Date.parse(d + "T00:00:00Z");
var versIso = (ms) => new Date(ms).toISOString().slice(0, 10);
var ajouterJours = (d, n) => versIso(versMs(d) + n * JOUR);
var ecartJours = (a, b) => Math.round((versMs(b) - versMs(a)) / JOUR);
function aujourdhui(now = /* @__PURE__ */ new Date()) {
	const p = (n) => String(n).padStart(2, "0");
	return `${now.getFullYear()}-${p(now.getMonth() + 1)}-${p(now.getDate())}`;
}
var formatDate = (d, o = {
	weekday: "long",
	day: "numeric",
	month: "long"
}) => new Intl.DateTimeFormat("fr-FR", {
	...o,
	timeZone: "UTC"
}).format(new Date(versMs(d))).replace(/\b1 (?=\p{L})/u, "1er ");
/** 15:00 devient 15h, 20:30 devient 20h30. */
var formatHeure = (h) => h.replace(/^0/, "").replace(":00", "h").replace(":", "h");
var BACS = {
	jaune: {
		nom: "Tri sélectif",
		quoi: "Emballages et papiers",
		fond: "#F6C915",
		texte: "#1D2340",
		phrase: "le bac de tri"
	},
	ordures: {
		nom: "Ordures ménagères",
		quoi: "Déchets non triables",
		fond: "#4A5568",
		texte: "#FFFFFF",
		phrase: "les ordures ménagères"
	},
	verre: {
		nom: "Verre",
		quoi: "Bouteilles, pots et bocaux",
		fond: "#1F6B4A",
		texte: "#FFFFFF",
		phrase: "le verre"
	},
	vegetaux: {
		nom: "Végétaux",
		quoi: "Tontes, feuilles et branches",
		fond: "#7A4E1D",
		texte: "#FFFFFF",
		phrase: "les végétaux"
	},
	encombrants: {
		nom: "Encombrants",
		quoi: "Meubles et gros objets",
		fond: "#5B3F8C",
		texte: "#FFFFFF",
		phrase: "les encombrants"
	}
};
/** Passages des collectes d'un secteur, de `depuis` inclus à `depuis + jours` inclus. */
function passages(collectes, secteur, depuis, jours) {
	const fin = ajouterJours(depuis, jours);
	const res = [];
	for (const c of collectes) {
		if (secteur !== null && c.secteur && c.secteur !== secteur) continue;
		const pousser = (prevue) => {
			const rempl = c.exceptions?.[prevue];
			if (rempl === "") return;
			const date = rempl ?? prevue;
			if (date >= depuis && date <= fin) res.push({
				cle: `${c.id}@${prevue}`,
				date,
				prevue,
				type: c.type,
				collecteId: c.id,
				aConfirmer: rempl === void 0 && !!c.confirmeJusque && prevue > c.confirmeJusque,
				note: c.note ?? ""
			});
		};
		for (const d of c.dates ?? []) pousser(d);
		if (!c.intervalle) {
			if (!c.dates) pousser(c.debut);
			continue;
		}
		const min = ajouterJours(depuis, -31);
		const max = ajouterJours(fin, 31);
		const sauts = Math.max(0, Math.ceil(ecartJours(c.debut, min) / c.intervalle));
		for (let d = ajouterJours(c.debut, sauts * c.intervalle); d <= max; d = ajouterJours(d, c.intervalle)) pousser(d);
	}
	return res.sort((a, b) => a.date.localeCompare(b.date) || a.type.localeCompare(b.type));
}
// src/donnees.ts
var BOITE = "koikan-v3";
try {
	caches.keys().then((l) => l.filter((k) => k !== BOITE).forEach((k) => void caches.delete(k)), () => {});
} catch {}
/** Même découpage que scripts/outils.mjs du dépôt de données : des carrés d'environ 37 km sur 33 km. */
var LARGEUR = .5;
var HAUTEUR = .3;
function zonesAutour(p, km) {
	const dy = km / 111.2, dx = km / (111.2 * Math.cos(p.lat * Math.PI / 180)), l = [];
	for (let x = Math.floor((p.lon - dx) / LARGEUR); x <= Math.floor((p.lon + dx) / LARGEUR); x++) for (let y = Math.floor((p.lat - dy) / HAUTEUR); y <= Math.floor((p.lat + dy) / HAUTEUR); y++) l.push(`${x}_${y}`);
	return l;
}
// node_modules/react/cjs/react.production.js
/**
* @license React
* react.production.js
*
* Copyright (c) Meta Platforms, Inc. and affiliates.
*
* This source code is licensed under the MIT license found in the
* LICENSE file in the root directory of this source tree.
*/
var require_react_production = /* @__PURE__ */ __commonJSMin(((exports) => {
	var ReactNoopUpdateQueue = {
		isMounted: function() {
			return !1;
		},
		enqueueForceUpdate: function() {},
		enqueueReplaceState: function() {},
		enqueueSetState: function() {}
	};
	var assign = Object.assign;
	var emptyObject = {};
	function Component(props, context, updater) {
		this.props = props;
		this.context = context;
		this.refs = emptyObject;
		this.updater = updater || ReactNoopUpdateQueue;
	}
	Component.prototype.isReactComponent = {};
	Component.prototype.setState = function(partialState, callback) {
		if ("object" !== typeof partialState && "function" !== typeof partialState && null != partialState) throw Error("takes an object of state variables to update or a function which returns an object of state variables.");
		this.updater.enqueueSetState(this, partialState, callback, "setState");
	};
	Component.prototype.forceUpdate = function(callback) {
		this.updater.enqueueForceUpdate(this, callback, "forceUpdate");
	};
	function ComponentDummy() {}
	ComponentDummy.prototype = Component.prototype;
	function PureComponent(props, context, updater) {
		this.props = props;
		this.context = context;
		this.refs = emptyObject;
		this.updater = updater || ReactNoopUpdateQueue;
	}
	var pureComponentPrototype = PureComponent.prototype = new ComponentDummy();
	pureComponentPrototype.constructor = PureComponent;
	assign(pureComponentPrototype, Component.prototype);
	pureComponentPrototype.isPureReactComponent = !0;
}));
(/* @__PURE__ */ __commonJSMin(((exports, module) => {
	module.exports = require_react_production();
})))();
var data_default = {
	date: "2026-12-26",
	communes: [
		[
			"78003",
			"Ablis",
			"78660",
			1.833,
			48.5172
		],
		[
			"28001",
			"Abondant",
			"28410",
			1.4396,
			48.785
		],
		[
			"78005",
			"Achères",
			"78260",
			2.0699,
			48.9607
		],
		[
			"78006",
			"Adainville",
			"78113",
			1.653,
			48.7227
		],
		[
			"78007",
			"Aigremont",
			"78240",
			2.0179,
			48.9022
		],
		[
			"28003",
			"Allainville",
			"28500",
			1.3023,
			48.7222
		],
		[
			"78009",
			"Allainville",
			"78660",
			1.8964,
			48.4584
		],
		[
			"28004",
			"Allonnes",
			"28150",
			1.6562,
			48.3297
		],
		[
			"28005",
			"Alluyes",
			"28800",
			1.3665,
			48.2296
		],
		[
			"28006",
			"Amilly",
			"28300",
			1.396,
			48.4437
		],
		[
			"78013",
			"Andelu",
			"78770",
			1.8235,
			48.8791
		],
		[
			"78015",
			"Andrésy",
			"78570",
			2.0606,
			48.9823
		],
		[
			"28007",
			"Anet",
			"28260",
			1.4391,
			48.8569
		],
		[
			"28236",
			"Arcisses",
			"28400",
			.8366,
			48.3337
		],
		[
			"28008",
			"Ardelles",
			"28170",
			1.1734,
			48.5453
		],
		[
			"28009",
			"Ardelu",
			"28700",
			1.9121,
			48.3531
		],
		[
			"28010",
			"Argenvilliers",
			"28480",
			.9568,
			48.261
		],
		[
			"78020",
			"Arnouville-lès-Mantes",
			"78790",
			1.7311,
			48.9113
		],
		[
			"78029",
			"Aubergenville",
			"78410",
			1.8559,
			48.9591
		],
		[
			"78030",
			"Auffargis",
			"78610",
			1.8875,
			48.7002
		],
		[
			"78031",
			"Auffreville-Brasseuil",
			"78930",
			1.7088,
			48.9518
		],
		[
			"78033",
			"Aulnay-sur-Mauldre",
			"78126",
			1.8437,
			48.9292
		],
		[
			"28013",
			"Aunay-sous-Auneau",
			"28700",
			1.8075,
			48.442
		],
		[
			"28014",
			"Aunay-sous-Crécy",
			"28500",
			1.3054,
			48.6714
		],
		[
			"28015",
			"Auneau-Bleury-Saint-Symphorien",
			"28700",
			1.7754,
			48.4632
		],
		[
			"78034",
			"Auteuil",
			"78770",
			1.8186,
			48.8406
		],
		[
			"28018",
			"Authon-du-Perche",
			"28330",
			.8968,
			48.1949
		],
		[
			"78036",
			"Autouillet",
			"78770",
			1.8036,
			48.8499
		],
		[
			"28019",
			"Baigneaux",
			"28140",
			1.8142,
			48.1282
		],
		[
			"28023",
			"Bailleau-Armenonville",
			"28320",
			1.6532,
			48.5322
		],
		[
			"28022",
			"Bailleau-l'Évêque",
			"28300",
			1.3962,
			48.4897
		],
		[
			"28021",
			"Bailleau-le-Pin",
			"28120",
			1.3305,
			48.3662
		],
		[
			"78043",
			"Bailly",
			"78870",
			2.0789,
			48.8396
		],
		[
			"28024",
			"Barjouville",
			"28630",
			1.4778,
			48.4101
		],
		[
			"28026",
			"Baudreville",
			"28310",
			1.9056,
			48.332
		],
		[
			"78048",
			"Bazainville",
			"78550",
			1.6666,
			48.8041
		],
		[
			"78049",
			"Bazemont",
			"78580",
			1.8654,
			48.9282
		],
		[
			"28028",
			"Bazoches-en-Dunois",
			"28140",
			1.5684,
			48.1018
		],
		[
			"28029",
			"Bazoches-les-Hautes",
			"28140",
			1.8098,
			48.1572
		],
		[
			"78050",
			"Bazoches-sur-Guyonne",
			"78490",
			1.86,
			48.7783
		],
		[
			"28030",
			"Beauche",
			"28270",
			.9685,
			48.6846
		],
		[
			"28031",
			"Beaumont-les-Autels",
			"28480",
			.9593,
			48.2571
		],
		[
			"28032",
			"Beauvilliers",
			"28150",
			1.6516,
			48.2978
		],
		[
			"78053",
			"Béhoust",
			"78910",
			1.7216,
			48.8304
		],
		[
			"28033",
			"Belhomert-Guéhouville",
			"28240",
			1.0573,
			48.5025
		],
		[
			"78057",
			"Bennecourt",
			"78270",
			1.5699,
			49.0411
		],
		[
			"28035",
			"Berchères-les-Pierres",
			"28630",
			1.552,
			48.3852
		],
		[
			"28034",
			"Berchères-Saint-Germain",
			"28300",
			1.4821,
			48.5347
		],
		[
			"28036",
			"Berchères-sur-Vesgre",
			"28260",
			1.5416,
			48.8418
		],
		[
			"28037",
			"Bérou-la-Mulotière",
			"28270",
			1.0495,
			48.7464
		],
		[
			"28038",
			"Béthonvilliers",
			"28330",
			.9081,
			48.2216
		],
		[
			"28039",
			"Béville-le-Comte",
			"28700",
			1.7112,
			48.4361
		],
		[
			"78062",
			"Beynes",
			"78650",
			1.8759,
			48.8562
		],
		[
			"28040",
			"Billancelles",
			"28190",
			1.2157,
			48.4867
		],
		[
			"28041",
			"Blandainville",
			"28120",
			1.2922,
			48.3091
		],
		[
			"78068",
			"Blaru",
			"78270",
			1.4783,
			49.0485
		],
		[
			"78070",
			"Boinville-en-Mantois",
			"78930",
			1.7565,
			48.9296
		],
		[
			"78071",
			"Boinville-le-Gaillard",
			"78660",
			1.8717,
			48.4937
		],
		[
			"78072",
			"Boinvilliers",
			"78200",
			1.6607,
			48.918
		],
		[
			"78073",
			"Bois-d'Arcy",
			"78390",
			2.0311,
			48.8011
		],
		[
			"78076",
			"Boissets",
			"78910",
			1.5834,
			48.8609
		],
		[
			"28045",
			"Boissy-en-Drouais",
			"28500",
			1.2615,
			48.7286
		],
		[
			"28046",
			"Boissy-lès-Perche",
			"28340",
			.8887,
			48.6854
		],
		[
			"78082",
			"Boissy-Mauvoisin",
			"78200",
			1.5796,
			48.9645
		],
		[
			"78084",
			"Boissy-sans-Avoir",
			"78490",
			1.7976,
			48.8192
		],
		[
			"28047",
			"Boisville-la-Saint-Père",
			"28150",
			1.6944,
			48.3274
		],
		[
			"28049",
			"Boncé",
			"28150",
			1.5046,
			48.3082
		],
		[
			"28050",
			"Boncourt",
			"28260",
			1.4626,
			48.8471
		],
		[
			"78087",
			"Bonnelles",
			"78830",
			2.0281,
			48.6183
		],
		[
			"28051",
			"Bonneval",
			"28800",
			1.3854,
			48.1815
		],
		[
			"78089",
			"Bonnières-sur-Seine",
			"78270",
			1.5787,
			49.0372
		],
		[
			"78090",
			"Bouafle",
			"78410",
			1.897,
			48.9658
		],
		[
			"78092",
			"Bougival",
			"78380",
			2.1398,
			48.8608
		],
		[
			"28052",
			"Bouglainval",
			"28130",
			1.5049,
			48.5654
		],
		[
			"78096",
			"Bourdonné",
			"78113",
			1.6626,
			48.7561
		],
		[
			"28056",
			"Boutigny-Prouais",
			"28410",
			1.5874,
			48.7447
		],
		[
			"28057",
			"Bouville",
			"28800",
			1.3795,
			48.259
		],
		[
			"28058",
			"Bréchamps",
			"28210",
			1.5219,
			48.672
		],
		[
			"78104",
			"Breuil-Bois-Robert",
			"78930",
			1.7146,
			48.9448
		],
		[
			"78107",
			"Bréval",
			"78980",
			1.5339,
			48.9446
		],
		[
			"28059",
			"Brezolles",
			"28270",
			1.0727,
			48.6901
		],
		[
			"28060",
			"Briconville",
			"28300",
			1.3874,
			48.5286
		],
		[
			"28061",
			"Brou",
			"28160",
			1.1662,
			48.2113
		],
		[
			"28062",
			"Broué",
			"28410",
			1.5224,
			48.7499
		],
		[
			"78113",
			"Brueil-en-Vexin",
			"78440",
			1.8167,
			49.0301
		],
		[
			"28064",
			"Bû",
			"28410",
			1.4929,
			48.7973
		],
		[
			"78117",
			"Buc",
			"78530",
			2.1259,
			48.7741
		],
		[
			"78118",
			"Buchelay",
			"78200",
			1.6724,
			48.9804
		],
		[
			"28065",
			"Bullainville",
			"28800",
			1.5092,
			48.1715
		],
		[
			"78120",
			"Bullion",
			"78830",
			1.9992,
			48.621
		],
		[
			"78123",
			"Carrières-sous-Poissy",
			"78955",
			2.0342,
			48.9438
		],
		[
			"78124",
			"Carrières-sur-Seine",
			"78420",
			2.1764,
			48.9061
		],
		[
			"28067",
			"Cernay",
			"28120",
			1.2377,
			48.3838
		],
		[
			"78128",
			"Cernay-la-Ville",
			"78720",
			1.9715,
			48.6732
		],
		[
			"28068",
			"Challet",
			"28300",
			1.4352,
			48.5536
		],
		[
			"78133",
			"Chambourcy",
			"78240",
			2.0399,
			48.9061
		],
		[
			"28070",
			"Champhol",
			"28300",
			1.5001,
			48.4689
		],
		[
			"28071",
			"Champrond-en-Gâtine",
			"28240",
			1.0736,
			48.4014
		],
		[
			"28072",
			"Champrond-en-Perchet",
			"28400",
			.868,
			48.3107
		],
		[
			"28073",
			"Champseru",
			"28700",
			1.6555,
			48.4922
		],
		[
			"78138",
			"Chanteloup-les-Vignes",
			"78570",
			2.0302,
			48.9784
		],
		[
			"28078",
			"Chapelle-Guillaume",
			"28330",
			.9076,
			48.1152
		],
		[
			"28079",
			"Chapelle-Royale",
			"28290",
			1.0539,
			48.1435
		],
		[
			"78140",
			"Chapet",
			"78130",
			1.934,
			48.9673
		],
		[
			"28080",
			"Charbonnières",
			"28330",
			.9353,
			48.1922
		],
		[
			"28081",
			"Charonville",
			"28120",
			1.3056,
			48.281
		],
		[
			"28082",
			"Charpont",
			"28500",
			1.4383,
			48.6999
		],
		[
			"28084",
			"Chartainvilliers",
			"28130",
			1.5534,
			48.5448
		],
		[
			"28085",
			"Chartres",
			"28000",
			1.4891,
			48.4439
		],
		[
			"28086",
			"Chassant",
			"28480",
			1.0625,
			48.2941
		],
		[
			"28087",
			"Châtaincourt",
			"28270",
			1.2271,
			48.6944
		],
		[
			"28088",
			"Châteaudun",
			"28200",
			1.328,
			48.0704
		],
		[
			"78143",
			"Châteaufort",
			"78117",
			2.0921,
			48.7373
		],
		[
			"28089",
			"Châteauneuf-en-Thymerais",
			"28170",
			1.2421,
			48.581
		],
		[
			"28092",
			"Châtenay",
			"28700",
			1.8832,
			48.3587
		],
		[
			"78146",
			"Chatou",
			"78400",
			2.1575,
			48.8899
		],
		[
			"28094",
			"Chaudon",
			"28210",
			1.4992,
			48.6595
		],
		[
			"28095",
			"Chauffours",
			"28120",
			1.347,
			48.3949
		],
		[
			"78147",
			"Chaufour-lès-Bonnières",
			"78270",
			1.4832,
			49.0156
		],
		[
			"78152",
			"Chavenay",
			"78450",
			1.9864,
			48.8539
		],
		[
			"28098",
			"Cherisy",
			"28500",
			1.424,
			48.7476
		],
		[
			"78160",
			"Chevreuse",
			"78460",
			2.0442,
			48.7075
		],
		[
			"78162",
			"Choisel",
			"78460",
			2.0178,
			48.6866
		],
		[
			"28099",
			"Chuisnes",
			"28190",
			1.2071,
			48.4467
		],
		[
			"28100",
			"Cintray",
			"28300",
			1.3671,
			48.4482
		],
		[
			"78163",
			"Civry-la-Forêt",
			"78910",
			1.6153,
			48.8671
		],
		[
			"78164",
			"Clairefontaine-en-Yvelines",
			"78120",
			1.9101,
			48.6122
		],
		[
			"28102",
			"Clévilliers",
			"28300",
			1.3887,
			48.5434
		],
		[
			"28103",
			"Cloyes-les-Trois-Rivières",
			"28220",
			1.2335,
			47.9973
		],
		[
			"78168",
			"Coignières",
			"78310",
			1.9179,
			48.7475
		],
		[
			"28104",
			"Coltainville",
			"28300",
			1.5851,
			48.4861
		],
		[
			"28105",
			"Combres",
			"28480",
			1.0634,
			48.3254
		],
		[
			"78171",
			"Condé-sur-Vesgre",
			"78113",
			1.6611,
			48.7414
		],
		[
			"78172",
			"Conflans-Sainte-Honorine",
			"78700",
			2.0947,
			48.9938
		],
		[
			"28106",
			"Conie-Molitard",
			"28200",
			1.4396,
			48.1129
		],
		[
			"28107",
			"Corancez",
			"28630",
			1.5194,
			48.3667
		],
		[
			"28108",
			"Cormainville",
			"28140",
			1.6108,
			48.1365
		],
		[
			"28111",
			"Coudray-au-Perche",
			"28330",
			.8552,
			48.2318
		],
		[
			"28113",
			"Coulombs",
			"28210",
			1.5419,
			48.6506
		],
		[
			"28114",
			"Courbehaye",
			"28140",
			1.6081,
			48.1594
		],
		[
			"78185",
			"Courgent",
			"78790",
			1.663,
			48.8918
		],
		[
			"28116",
			"Courville-sur-Eure",
			"28190",
			1.2401,
			48.4487
		],
		[
			"78188",
			"Cravent",
			"78270",
			1.4904,
			48.9907
		],
		[
			"28117",
			"Crécy-Couvé",
			"28500",
			1.2827,
			48.6717
		],
		[
			"78189",
			"Crespières",
			"78121",
			1.9239,
			48.8816
		],
		[
			"28118",
			"Croisilles",
			"28210",
			1.504,
			48.6893
		],
		[
			"78190",
			"Croissy-sur-Seine",
			"78290",
			2.1477,
			48.8805
		],
		[
			"28120",
			"Crucey-Villages",
			"28270",
			1.0781,
			48.6673
		],
		[
			"28121",
			"Dambron",
			"28140",
			1.8726,
			48.1143
		],
		[
			"28122",
			"Dammarie",
			"28360",
			1.4931,
			48.3441
		],
		[
			"78192",
			"Dammartin-en-Serve",
			"78111",
			1.6186,
			48.903
		],
		[
			"78193",
			"Dampierre-en-Yvelines",
			"78720",
			1.9858,
			48.7051
		],
		[
			"28123",
			"Dampierre-sous-Brou",
			"28160",
			1.1124,
			48.2114
		],
		[
			"28124",
			"Dampierre-sur-Avre",
			"28350",
			1.1496,
			48.7626
		],
		[
			"28126",
			"Dancy",
			"28800",
			1.4642,
			48.1503
		],
		[
			"28127",
			"Dangeau",
			"28160",
			1.2876,
			48.2087
		],
		[
			"28128",
			"Dangers",
			"28190",
			1.3509,
			48.5072
		],
		[
			"78194",
			"Dannemarie",
			"78550",
			1.607,
			48.7619
		],
		[
			"78196",
			"Davron",
			"78810",
			1.9442,
			48.8651
		],
		[
			"28129",
			"Denonville",
			"28700",
			1.8115,
			48.3915
		],
		[
			"28130",
			"Digny",
			"28250",
			1.1528,
			48.5372
		],
		[
			"28132",
			"Donnemain-Saint-Mamès",
			"28200",
			1.3687,
			48.1068
		],
		[
			"28134",
			"Dreux",
			"28100",
			1.3709,
			48.736
		],
		[
			"78202",
			"Drocourt",
			"78440",
			1.7706,
			49.0567
		],
		[
			"28135",
			"Droue-sur-Drouette",
			"28230",
			1.7031,
			48.6013
		],
		[
			"28136",
			"Écluzelles",
			"28500",
			1.4247,
			48.7097
		],
		[
			"78206",
			"Ecquevilly",
			"78920",
			1.9242,
			48.9491
		],
		[
			"28137",
			"Écrosnes",
			"28320",
			1.7273,
			48.545
		],
		[
			"78208",
			"Élancourt",
			"78990",
			1.9494,
			48.7683
		],
		[
			"78209",
			"Émancé",
			"78125",
			1.73,
			48.5887
		],
		[
			"28406",
			"Éole-en-Beauce",
			"28150",
			1.7035,
			48.2173
		],
		[
			"28139",
			"Épeautrolles",
			"28120",
			1.3269,
			48.3091
		],
		[
			"28140",
			"Épernon",
			"28230",
			1.674,
			48.6103
		],
		[
			"78217",
			"Épône",
			"78680",
			1.8126,
			48.9576
		],
		[
			"28141",
			"Ermenonville-la-Grande",
			"28120",
			1.3852,
			48.3371
		],
		[
			"28142",
			"Ermenonville-la-Petite",
			"28120",
			1.3538,
			48.2962
		],
		[
			"28143",
			"Escorpain",
			"28270",
			1.2103,
			48.7212
		],
		[
			"78227",
			"Évecquemont",
			"78740",
			1.9441,
			49.0139
		],
		[
			"28146",
			"Faverolles",
			"28210",
			1.5798,
			48.6874
		],
		[
			"28147",
			"Favières",
			"28170",
			1.227,
			48.5292
		],
		[
			"78231",
			"Favrieux",
			"78200",
			1.6423,
			48.9433
		],
		[
			"28151",
			"Fessanvilliers-Mattanvilliers",
			"28270",
			1.0468,
			48.7129
		],
		[
			"78233",
			"Feucherolles",
			"78810",
			1.9739,
			48.8745
		],
		[
			"28153",
			"Flacey",
			"28800",
			1.35,
			48.1479
		],
		[
			"78234",
			"Flacourt",
			"78200",
			1.6476,
			48.9286
		],
		[
			"78236",
			"Flexanville",
			"78910",
			1.7386,
			48.8561
		],
		[
			"78237",
			"Flins-Neuve-Église",
			"78790",
			1.578,
			48.8906
		],
		[
			"78238",
			"Flins-sur-Seine",
			"78410",
			1.87,
			48.9627
		],
		[
			"78239",
			"Follainville-Dennemont",
			"78520",
			1.7138,
			49.0218
		],
		[
			"28154",
			"Fontaine-la-Guyon",
			"28190",
			1.3115,
			48.4744
		],
		[
			"28155",
			"Fontaine-les-Ribouts",
			"28170",
			1.2546,
			48.6539
		],
		[
			"28156",
			"Fontaine-Simon",
			"28240",
			1.0173,
			48.504
		],
		[
			"78242",
			"Fontenay-le-Fleury",
			"78330",
			2.0457,
			48.8109
		],
		[
			"78245",
			"Fontenay-Mauvoisin",
			"78200",
			1.6538,
			48.966
		],
		[
			"78246",
			"Fontenay-Saint-Père",
			"78440",
			1.7554,
			49.0246
		],
		[
			"28157",
			"Fontenay-sur-Conie",
			"28140",
			1.6654,
			48.1645
		],
		[
			"28158",
			"Fontenay-sur-Eure",
			"28630",
			1.4119,
			48.3952
		],
		[
			"28160",
			"Francourville",
			"28700",
			1.661,
			48.4048
		],
		[
			"28161",
			"Frazé",
			"28160",
			1.0976,
			48.2625
		],
		[
			"78255",
			"Freneuse",
			"78840",
			1.6005,
			49.0482
		],
		[
			"28164",
			"Fresnay-l'Évêque",
			"28310",
			1.8219,
			48.265
		],
		[
			"28162",
			"Fresnay-le-Comte",
			"28360",
			1.4761,
			48.3028
		],
		[
			"28163",
			"Fresnay-le-Gilmert",
			"28300",
			1.4204,
			48.5137
		],
		[
			"28166",
			"Friaize",
			"28240",
			1.1349,
			48.4316
		],
		[
			"28167",
			"Fruncé",
			"28190",
			1.2246,
			48.4071
		],
		[
			"78261",
			"Gaillon-sur-Montcient",
			"78250",
			1.8919,
			49.0241
		],
		[
			"28168",
			"Gallardon",
			"28320",
			1.6899,
			48.5254
		],
		[
			"78262",
			"Galluis",
			"78490",
			1.7959,
			48.796
		],
		[
			"78263",
			"Gambais",
			"78950",
			1.6745,
			48.7735
		],
		[
			"78264",
			"Gambaiseuil",
			"78490",
			1.7332,
			48.7569
		],
		[
			"78265",
			"Garancières",
			"78890",
			1.755,
			48.8223
		],
		[
			"28169",
			"Garancières-en-Beauce",
			"28700",
			1.9184,
			48.4361
		],
		[
			"28170",
			"Garancières-en-Drouais",
			"28500",
			1.2841,
			48.7028
		],
		[
			"78267",
			"Gargenville",
			"78440",
			1.8097,
			48.9898
		],
		[
			"28171",
			"Garnay",
			"28500",
			1.34,
			48.7035
		],
		[
			"28172",
			"Gas",
			"28320",
			1.6649,
			48.5677
		],
		[
			"28173",
			"Gasville-Oisème",
			"28300",
			1.5381,
			48.4668
		],
		[
			"78269",
			"Gazeran",
			"78125",
			1.7753,
			48.6363
		],
		[
			"28177",
			"Gellainville",
			"28630",
			1.5334,
			48.4162
		],
		[
			"28178",
			"Germainville",
			"28500",
			1.484,
			48.7427
		],
		[
			"28180",
			"Gilles",
			"28260",
			1.5146,
			48.9116
		],
		[
			"28182",
			"Gohory",
			"28160",
			1.2288,
			48.1671
		],
		[
			"78276",
			"Gommecourt",
			"78270",
			1.5943,
			49.0753
		],
		[
			"28183",
			"Gommerville",
			"28310 28700",
			1.945,
			48.346
		],
		[
			"28184",
			"Gouillons",
			"28310",
			1.8398,
			48.3424
		],
		[
			"78278",
			"Goupillières",
			"78770",
			1.7606,
			48.8767
		],
		[
			"28185",
			"Goussainville",
			"28410",
			1.5552,
			48.7764
		],
		[
			"78281",
			"Goussonville",
			"78930",
			1.7651,
			48.9197
		],
		[
			"78283",
			"Grandchamp",
			"78113",
			1.6054,
			48.7106
		],
		[
			"78285",
			"Gressey",
			"78550",
			1.6088,
			48.8313
		],
		[
			"78289",
			"Grosrouvre",
			"78490",
			1.7617,
			48.7819
		],
		[
			"28187",
			"Guainville",
			"28260",
			1.4921,
			48.9152
		],
		[
			"78290",
			"Guernes",
			"78520",
			1.6364,
			49.0114
		],
		[
			"78291",
			"Guerville",
			"78930",
			1.7349,
			48.9452
		],
		[
			"28189",
			"Guilleville",
			"28310",
			1.8116,
			48.2256
		],
		[
			"28190",
			"Guillonville",
			"28140",
			1.6612,
			48.0925
		],
		[
			"78296",
			"Guitrancourt",
			"78440",
			1.7781,
			49.0085
		],
		[
			"78297",
			"Guyancourt",
			"78280",
			2.0703,
			48.7708
		],
		[
			"28191",
			"Hanches",
			"28130",
			1.6426,
			48.6006
		],
		[
			"28192",
			"Happonvilliers",
			"28480",
			1.1087,
			48.3248
		],
		[
			"78299",
			"Hardricourt",
			"78250",
			1.8942,
			49.0077
		],
		[
			"78300",
			"Hargeville",
			"78790",
			1.7416,
			48.8903
		],
		[
			"28193",
			"Havelu",
			"28410",
			1.533,
			48.7877
		],
		[
			"78305",
			"Herbeville",
			"78580",
			1.8869,
			48.9061
		],
		[
			"78307",
			"Hermeray",
			"78125",
			1.688,
			48.6496
		],
		[
			"78310",
			"Houdan",
			"78550",
			1.6023,
			48.7897
		],
		[
			"78311",
			"Houilles",
			"78800",
			2.1865,
			48.9232
		],
		[
			"28194",
			"Houville-la-Branche",
			"28700",
			1.6446,
			48.4427
		],
		[
			"28195",
			"Houx",
			"28130",
			1.62,
			48.5662
		],
		[
			"28196",
			"Illiers-Combray",
			"28120",
			1.2466,
			48.2985
		],
		[
			"28197",
			"Intréville",
			"28310",
			1.9369,
			48.2964
		],
		[
			"78314",
			"Issou",
			"78440",
			1.7931,
			48.9885
		],
		[
			"28198",
			"Jallans",
			"28200",
			1.3709,
			48.0749
		],
		[
			"78317",
			"Jambville",
			"78440",
			1.8538,
			49.0461
		],
		[
			"28199",
			"Janville-en-Beauce",
			"28310",
			1.8827,
			48.2001
		],
		[
			"28200",
			"Jaudrais",
			"28250",
			1.1282,
			48.5774
		],
		[
			"78321",
			"Jouars-Pontchartrain",
			"78760",
			1.9008,
			48.802
		],
		[
			"28201",
			"Jouy",
			"28300",
			1.5505,
			48.5118
		],
		[
			"78322",
			"Jouy-en-Josas",
			"78350",
			2.1686,
			48.7647
		],
		[
			"78324",
			"Jouy-Mauvoisin",
			"78200",
			1.6488,
			48.9746
		],
		[
			"78325",
			"Jumeauville",
			"78580",
			1.7876,
			48.9104
		],
		[
			"78327",
			"Juziers",
			"78820",
			1.8456,
			48.9931
		],
		[
			"78224",
			"L'Étang-la-Ville",
			"78620",
			2.0726,
			48.8713
		],
		[
			"28027",
			"La Bazoche-Gouet",
			"28330",
			.9796,
			48.1378
		],
		[
			"78077",
			"La Boissière-École",
			"78125",
			1.6482,
			48.6811
		],
		[
			"28048",
			"La Bourdinière-Saint-Loup",
			"28360",
			1.4112,
			48.3184
		],
		[
			"78125",
			"La Celle-les-Bordes",
			"78720",
			1.9548,
			48.6401
		],
		[
			"78126",
			"La Celle-Saint-Cloud",
			"78170",
			2.1362,
			48.8484
		],
		[
			"28074",
			"La Chapelle-d'Aunainville",
			"28700",
			1.8071,
			48.417
		],
		[
			"28075",
			"La Chapelle-du-Noyer",
			"28200",
			1.3132,
			48.0553
		],
		[
			"28076",
			"La Chapelle-Forainvilliers",
			"28500",
			1.5015,
			48.7293
		],
		[
			"28077",
			"La Chapelle-Fortin",
			"28340",
			.8638,
			48.6446
		],
		[
			"28096",
			"La Chaussée-d'Ivry",
			"28260",
			1.4797,
			48.8825
		],
		[
			"28119",
			"La Croix-du-Perche",
			"28480",
			1.0489,
			48.2743
		],
		[
			"78230",
			"La Falaise",
			"78410",
			1.832,
			48.9451
		],
		[
			"28149",
			"La Ferté-Vidame",
			"28340",
			.9009,
			48.6115
		],
		[
			"28159",
			"La Framboisière",
			"28250",
			1.014,
			48.5951
		],
		[
			"28175",
			"La Gaudaine",
			"28400",
			.9291,
			48.3026
		],
		[
			"78302",
			"La Hauteville",
			"78113",
			1.6182,
			48.704
		],
		[
			"28214",
			"La Loupe",
			"28240",
			1.0144,
			48.4714
		],
		[
			"28231",
			"La Mancelière",
			"28270",
			.995,
			48.6485
		],
		[
			"28310",
			"La Puisaye",
			"28250",
			.9576,
			48.6088
		],
		[
			"78513",
			"La Queue-les-Yvelines",
			"78940",
			1.7647,
			48.8056
		],
		[
			"28368",
			"La Saucelle",
			"28250",
			1.0291,
			48.6306
		],
		[
			"78644",
			"La Verrière",
			"78320",
			1.9579,
			48.7575
		],
		[
			"78668",
			"La Villeneuve-en-Chevrie",
			"78270",
			1.5279,
			49.0149
		],
		[
			"78329",
			"Lainville-en-Vexin",
			"78440",
			1.8161,
			49.0599
		],
		[
			"28202",
			"Lamblore",
			"28340",
			.9161,
			48.6273
		],
		[
			"28203",
			"Landelles",
			"28190",
			1.2007,
			48.4674
		],
		[
			"28206",
			"Laons",
			"28270",
			1.1756,
			48.7048
		],
		[
			"28053",
			"Le Boullay-les-Deux-Églises",
			"28170",
			1.3286,
			48.6254
		],
		[
			"28054",
			"Le Boullay-Mivoye",
			"28210",
			1.4066,
			48.6476
		],
		[
			"28055",
			"Le Boullay-Thierry",
			"28210",
			1.431,
			48.6381
		],
		[
			"78158",
			"Le Chesnay-Rocquencourt",
			"78150",
			2.1253,
			48.8265
		],
		[
			"28110",
			"Le Coudray",
			"28630",
			1.4908,
			48.4304
		],
		[
			"28148",
			"Le Favril",
			"28190",
			1.1291,
			48.4634
		],
		[
			"28176",
			"Le Gault-Saint-Denis",
			"28800",
			1.4836,
			48.2443
		],
		[
			"28188",
			"Le Gué-de-Longroi",
			"28700",
			1.7177,
			48.5003
		],
		[
			"78396",
			"Le Mesnil-le-Roi",
			"78600",
			2.1225,
			48.928
		],
		[
			"78397",
			"Le Mesnil-Saint-Denis",
			"78320",
			1.9602,
			48.7399
		],
		[
			"28247",
			"Le Mesnil-Simon",
			"28260",
			1.5376,
			48.8962
		],
		[
			"28248",
			"Le Mesnil-Thomas",
			"28250",
			1.094,
			48.5998
		],
		[
			"78481",
			"Le Pecq",
			"78230",
			2.1063,
			48.8974
		],
		[
			"78486",
			"Le Perray-en-Yvelines",
			"78610",
			1.8545,
			48.6945
		],
		[
			"78502",
			"Le Port-Marly",
			"78560",
			2.1117,
			48.8784
		],
		[
			"78606",
			"Le Tartre-Gaudran",
			"78113",
			1.5957,
			48.6991
		],
		[
			"78608",
			"Le Tertre-Saint-Denis",
			"78980",
			1.6067,
			48.938
		],
		[
			"28385",
			"Le Thieulin",
			"28240",
			1.1324,
			48.4079
		],
		[
			"78623",
			"Le Tremblay-sur-Mauldre",
			"78490",
			1.8751,
			48.7785
		],
		[
			"78650",
			"Le Vésinet",
			"78110",
			2.1348,
			48.8946
		],
		[
			"78010",
			"Les Alluets-le-Roi",
			"78580",
			1.9187,
			48.9139
		],
		[
			"28016",
			"Les Autels-Villevillon",
			"28330",
			.997,
			48.1737
		],
		[
			"78108",
			"Les Bréviaires",
			"78610",
			1.814,
			48.708
		],
		[
			"28090",
			"Les Châtelets",
			"28270",
			1.0101,
			48.6492
		],
		[
			"28091",
			"Les Châtelliers-Notre-Dame",
			"28120",
			1.2034,
			48.3466
		],
		[
			"78165",
			"Les Clayes-sous-Bois",
			"78340",
			1.9864,
			48.821
		],
		[
			"28109",
			"Les Corvées-les-Yys",
			"28240",
			1.1408,
			48.3627
		],
		[
			"78220",
			"Les Essarts-le-Roi",
			"78690",
			1.8947,
			48.7175
		],
		[
			"28144",
			"Les Étilleux",
			"28330",
			.8233,
			48.2345
		],
		[
			"78343",
			"Les Loges-en-Josas",
			"78350",
			2.1404,
			48.7643
		],
		[
			"78398",
			"Les Mesnuls",
			"78490",
			1.8371,
			48.7581
		],
		[
			"78440",
			"Les Mureaux",
			"78130",
			1.9093,
			48.9934
		],
		[
			"28299",
			"Les Pinthières",
			"28210",
			1.567,
			48.7016
		],
		[
			"28314",
			"Les Ressuintes",
			"28340",
			.9376,
			48.5956
		],
		[
			"28422",
			"Les Villages Vovéens",
			"28150",
			1.6274,
			48.2725
		],
		[
			"28207",
			"Léthuin",
			"28700",
			1.8684,
			48.3681
		],
		[
			"28208",
			"Levainville",
			"28700",
			1.7434,
			48.4895
		],
		[
			"28209",
			"Lèves",
			"28300",
			1.4813,
			48.4691
		],
		[
			"28210",
			"Levesville-la-Chenard",
			"28310",
			1.8241,
			48.3035
		],
		[
			"78334",
			"Lévis-Saint-Nom",
			"78320",
			1.9486,
			48.7214
		],
		[
			"78335",
			"Limay",
			"78520",
			1.7358,
			48.9921
		],
		[
			"78337",
			"Limetz-Villez",
			"78270",
			1.5458,
			49.0609
		],
		[
			"28211",
			"Logron",
			"28200",
			1.2623,
			48.1477
		],
		[
			"28212",
			"Loigny-la-Bataille",
			"28140",
			1.7347,
			48.1214
		],
		[
			"78344",
			"Lommoye",
			"78270",
			1.5153,
			48.9941
		],
		[
			"78346",
			"Longnes",
			"78980",
			1.5861,
			48.9207
		],
		[
			"78349",
			"Longvilliers",
			"78730",
			1.9914,
			48.5784
		],
		[
			"28213",
			"Lormaye",
			"28210",
			1.5397,
			48.6469
		],
		[
			"78350",
			"Louveciennes",
			"78430",
			2.1125,
			48.8619
		],
		[
			"28215",
			"Louville-la-Chenard",
			"28150",
			1.787,
			48.325
		],
		[
			"28216",
			"Louvilliers-en-Drouais",
			"28500",
			1.2846,
			48.732
		],
		[
			"28217",
			"Louvilliers-lès-Perche",
			"28250",
			1.0788,
			48.6224
		],
		[
			"28218",
			"Lucé",
			"28110",
			1.4624,
			48.4378
		],
		[
			"28219",
			"Luigny",
			"28480",
			1.0242,
			48.2405
		],
		[
			"28220",
			"Luisant",
			"28600",
			1.4741,
			48.4294
		],
		[
			"28221",
			"Lumeau",
			"28140",
			1.7864,
			48.116
		],
		[
			"28222",
			"Luplanté",
			"28360",
			1.4008,
			48.2996
		],
		[
			"28223",
			"Luray",
			"28500",
			1.3947,
			48.7236
		],
		[
			"78354",
			"Magnanville",
			"78200",
			1.6812,
			48.9673
		],
		[
			"28225",
			"Magny",
			"28120",
			1.2615,
			48.349
		],
		[
			"78356",
			"Magny-les-Hameaux",
			"78114",
			2.084,
			48.724
		],
		[
			"28226",
			"Maillebois",
			"28170",
			1.1478,
			48.6312
		],
		[
			"28227",
			"Maintenon",
			"28130",
			1.5771,
			48.5865
		],
		[
			"28229",
			"Mainvilliers",
			"28300",
			1.4639,
			48.4508
		],
		[
			"28230",
			"Maisons",
			"28700",
			1.8439,
			48.4094
		],
		[
			"78358",
			"Maisons-Laffitte",
			"78600",
			2.1448,
			48.9461
		],
		[
			"28232",
			"Manou",
			"28240",
			.9803,
			48.5196
		],
		[
			"78361",
			"Mantes-la-Jolie",
			"78200",
			1.7153,
			48.9889
		],
		[
			"78362",
			"Mantes-la-Ville",
			"78711",
			1.7135,
			48.9779
		],
		[
			"28233",
			"Marboué",
			"28200",
			1.3316,
			48.1135
		],
		[
			"28234",
			"Marchéville",
			"28120",
			1.2522,
			48.368
		],
		[
			"28235",
			"Marchezais",
			"28410",
			1.5091,
			48.7729
		],
		[
			"78364",
			"Marcq",
			"78770",
			1.819,
			48.8597
		],
		[
			"78366",
			"Mareil-le-Guyon",
			"78490",
			1.8473,
			48.7898
		],
		[
			"78367",
			"Mareil-Marly",
			"78750",
			2.0771,
			48.8822
		],
		[
			"78368",
			"Mareil-sur-Mauldre",
			"78124",
			1.8656,
			48.8942
		],
		[
			"78372",
			"Marly-le-Roi",
			"78160",
			2.097,
			48.8682
		],
		[
			"28237",
			"Marolles-les-Buis",
			"28400",
			.9276,
			48.3609
		],
		[
			"28239",
			"Marville-Moutiers-Brûlé",
			"28500",
			1.3903,
			48.6756
		],
		[
			"78380",
			"Maule",
			"78580",
			1.8483,
			48.9091
		],
		[
			"78381",
			"Maulette",
			"78550",
			1.6246,
			48.7916
		],
		[
			"78382",
			"Maurecourt",
			"78780",
			2.0628,
			48.9965
		],
		[
			"78383",
			"Maurepas",
			"78310",
			1.9454,
			48.7621
		],
		[
			"28240",
			"Meaucé",
			"28240",
			1.0022,
			48.4868
		],
		[
			"78384",
			"Médan",
			"78670",
			1.9961,
			48.9529
		],
		[
			"78385",
			"Ménerville",
			"78200",
			1.6016,
			48.9662
		],
		[
			"78389",
			"Méré",
			"78490",
			1.82,
			48.7876
		],
		[
			"28242",
			"Méréglise",
			"28120",
			1.187,
			48.2896
		],
		[
			"78391",
			"Méricourt",
			"78270",
			1.6296,
			49.037
		],
		[
			"28243",
			"Mérouville",
			"28310",
			1.8976,
			48.2966
		],
		[
			"28245",
			"Meslay-le-Grenet",
			"28120",
			1.382,
			48.3673
		],
		[
			"28246",
			"Meslay-le-Vidame",
			"28360",
			1.4622,
			48.2806
		],
		[
			"78401",
			"Meulan-en-Yvelines",
			"78250",
			1.9099,
			49.0051
		],
		[
			"28249",
			"Mévoisins",
			"28130",
			1.5926,
			48.5491
		],
		[
			"28251",
			"Mézières-en-Drouais",
			"28500",
			1.4253,
			48.7251
		],
		[
			"78402",
			"Mézières-sur-Seine",
			"78970",
			1.7955,
			48.9612
		],
		[
			"78403",
			"Mézy-sur-Seine",
			"78250",
			1.8808,
			48.9995
		],
		[
			"28252",
			"Miermaigne",
			"28480",
			.9929,
			48.2465
		],
		[
			"28253",
			"Mignières",
			"28630",
			1.4261,
			48.359
		],
		[
			"78404",
			"Millemont",
			"78940",
			1.7448,
			48.8091
		],
		[
			"78406",
			"Milon-la-Chapelle",
			"78470",
			2.0492,
			48.7264
		],
		[
			"78407",
			"Mittainville",
			"78125",
			1.6235,
			48.6653
		],
		[
			"28254",
			"Mittainvilliers-Vérigny",
			"28190",
			1.3101,
			48.4983
		],
		[
			"28255",
			"Moinville-la-Jeulin",
			"28700",
			1.7004,
			48.3807
		],
		[
			"78410",
			"Moisson",
			"78840",
			1.67,
			49.0731
		],
		[
			"28256",
			"Moléans",
			"28200",
			1.3924,
			48.1138
		],
		[
			"28257",
			"Mondonville-Saint-Jean",
			"28700",
			1.8248,
			48.3643
		],
		[
			"78413",
			"Mondreville",
			"78980",
			1.5509,
			48.9033
		],
		[
			"78415",
			"Montainville",
			"78124",
			1.8596,
			48.8821
		],
		[
			"78416",
			"Montalet-le-Bois",
			"78440",
			1.8259,
			49.046
		],
		[
			"28259",
			"Montboissier",
			"28800",
			1.3928,
			48.2212
		],
		[
			"78417",
			"Montchauvet",
			"78790",
			1.6305,
			48.8915
		],
		[
			"78418",
			"Montesson",
			"78360",
			2.1497,
			48.9086
		],
		[
			"78420",
			"Montfort-l'Amaury",
			"78490",
			1.8089,
			48.778
		],
		[
			"28260",
			"Montharville",
			"28800",
			1.3302,
			48.1834
		],
		[
			"78423",
			"Montigny-le-Bretonneux",
			"78180",
			2.0376,
			48.7696
		],
		[
			"28261",
			"Montigny-le-Chartif",
			"28120",
			1.1529,
			48.2863
		],
		[
			"28263",
			"Montigny-sur-Avre",
			"28270",
			1.0202,
			48.7286
		],
		[
			"28264",
			"Montireau",
			"28240",
			1.0265,
			48.4083
		],
		[
			"28265",
			"Montlandon",
			"28240",
			1.0233,
			48.3914
		],
		[
			"28267",
			"Montreuil",
			"28500",
			1.3772,
			48.7767
		],
		[
			"28268",
			"Morainville",
			"28700",
			1.8268,
			48.3796
		],
		[
			"78431",
			"Morainvilliers",
			"78630",
			1.9346,
			48.9277
		],
		[
			"28269",
			"Morancez",
			"28630",
			1.4934,
			48.4066
		],
		[
			"28270",
			"Moriers",
			"28800",
			1.4371,
			48.2146
		],
		[
			"28271",
			"Morvilliers",
			"28340",
			.9362,
			48.6444
		],
		[
			"28272",
			"Mottereau",
			"28160",
			1.1763,
			48.2543
		],
		[
			"28273",
			"Moulhard",
			"28160",
			1.0441,
			48.2082
		],
		[
			"78437",
			"Mousseaux-sur-Seine",
			"78270",
			1.649,
			49.0434
		],
		[
			"28274",
			"Moutiers-en-Beauce",
			"28150",
			1.7738,
			48.2967
		],
		[
			"78439",
			"Mulcent",
			"78790",
			1.652,
			48.879
		],
		[
			"78442",
			"Neauphle-le-Château",
			"78640",
			1.8988,
			48.8136
		],
		[
			"78443",
			"Neauphle-le-Vieux",
			"78640",
			1.8637,
			48.8148
		],
		[
			"78444",
			"Neauphlette",
			"78980",
			1.525,
			48.9314
		],
		[
			"28275",
			"Néron",
			"28210",
			1.5144,
			48.6018
		],
		[
			"28319",
			"Neuville Saint Denis",
			"28310",
			1.9414,
			48.2798
		],
		[
			"28277",
			"Neuvy-en-Dunois",
			"28800",
			1.5367,
			48.2067
		],
		[
			"78451",
			"Nézel",
			"78410",
			1.8357,
			48.9457
		],
		[
			"28278",
			"Nogent-le-Phaye",
			"28630",
			1.5749,
			48.443
		],
		[
			"28279",
			"Nogent-le-Roi",
			"28210",
			1.5308,
			48.648
		],
		[
			"28280",
			"Nogent-le-Rotrou",
			"28400",
			.8217,
			48.3217
		],
		[
			"28281",
			"Nogent-sur-Eure",
			"28120",
			1.3619,
			48.3895
		],
		[
			"78455",
			"Noisy-le-Roi",
			"78590",
			2.0645,
			48.8436
		],
		[
			"28282",
			"Nonvilliers-Grandhoux",
			"28120",
			1.1725,
			48.3431
		],
		[
			"78320",
			"Notre-Dame-de-la-Mer",
			"78270",
			1.5285,
			49.0377
		],
		[
			"28283",
			"Nottonville",
			"28140",
			1.5059,
			48.1128
		],
		[
			"28284",
			"Oinville-Saint-Liphard",
			"28310",
			1.9167,
			48.2338
		],
		[
			"28285",
			"Oinville-sous-Auneau",
			"28700",
			1.7275,
			48.4659
		],
		[
			"78460",
			"Oinville-sur-Montcient",
			"78250",
			1.8522,
			49.0289
		],
		[
			"28286",
			"Ollé",
			"28120",
			1.296,
			48.3867
		],
		[
			"78464",
			"Orcemont",
			"78125",
			1.8108,
			48.587
		],
		[
			"28287",
			"Orgères-en-Beauce",
			"28140",
			1.6813,
			48.1458
		],
		[
			"78465",
			"Orgerus",
			"78910",
			1.702,
			48.8395
		],
		[
			"78466",
			"Orgeval",
			"78630",
			1.9748,
			48.9183
		],
		[
			"28289",
			"Ormoy",
			"28210",
			1.472,
			48.6204
		],
		[
			"78470",
			"Orphin",
			"78125",
			1.7798,
			48.5784
		],
		[
			"28290",
			"Orrouer",
			"28190",
			1.2878,
			48.4126
		],
		[
			"78472",
			"Orsonville",
			"78660",
			1.8364,
			48.4765
		],
		[
			"78474",
			"Orvilliers",
			"78910",
			1.6411,
			48.8589
		],
		[
			"78475",
			"Osmoy",
			"78910",
			1.7167,
			48.8661
		],
		[
			"28291",
			"Ouarville",
			"28150",
			1.7719,
			48.3544
		],
		[
			"28292",
			"Ouerre",
			"28500",
			1.4641,
			48.7004
		],
		[
			"28293",
			"Oulins",
			"28260",
			1.4725,
			48.8676
		],
		[
			"28294",
			"Oysonville",
			"28700",
			1.9528,
			48.394
		],
		[
			"78478",
			"Paray-Douaville",
			"78660",
			1.876,
			48.4623
		],
		[
			"78484",
			"Perdreauville",
			"78200",
			1.626,
			48.9669
		],
		[
			"28296",
			"Péronville",
			"28140",
			1.5835,
			48.0618
		],
		[
			"28298",
			"Pierres",
			"28130",
			1.5671,
			48.59
		],
		[
			"78490",
			"Plaisir",
			"78370",
			1.947,
			48.8173
		],
		[
			"78497",
			"Poigny-la-Forêt",
			"78125",
			1.758,
			48.6839
		],
		[
			"28300",
			"Poinville",
			"28310",
			1.9003,
			48.1766
		],
		[
			"78498",
			"Poissy",
			"78300",
			2.0427,
			48.9273
		],
		[
			"28301",
			"Poisvilliers",
			"28300",
			1.4686,
			48.5077
		],
		[
			"28302",
			"Pontgouin",
			"28190",
			1.1611,
			48.4816
		],
		[
			"78499",
			"Ponthévrard",
			"78730",
			1.9118,
			48.553
		],
		[
			"78501",
			"Porcheville",
			"78440",
			1.7768,
			48.9719
		],
		[
			"28303",
			"Poupry",
			"28140",
			1.8398,
			48.0991
		],
		[
			"28304",
			"Prasville",
			"28150",
			1.7085,
			48.2762
		],
		[
			"28305",
			"Pré-Saint-Évroult",
			"28800",
			1.4661,
			48.1843
		],
		[
			"28306",
			"Pré-Saint-Martin",
			"28800",
			1.4763,
			48.2213
		],
		[
			"28308",
			"Prudemanche",
			"28270",
			1.1364,
			48.7164
		],
		[
			"78506",
			"Prunay-en-Yvelines",
			"78660",
			1.7943,
			48.5278
		],
		[
			"28309",
			"Prunay-le-Gillon",
			"28360",
			1.6344,
			48.3646
		],
		[
			"78505",
			"Prunay-le-Temple",
			"78910",
			1.6735,
			48.8612
		],
		[
			"28312",
			"Puiseux",
			"28170",
			1.3746,
			48.6371
		],
		[
			"78516",
			"Raizeux",
			"78125",
			1.683,
			48.6241
		],
		[
			"78517",
			"Rambouillet",
			"78120",
			1.8197,
			48.6451
		],
		[
			"28313",
			"Réclainville",
			"28150",
			1.7454,
			48.3384
		],
		[
			"78518",
			"Rennemoulin",
			"78590",
			2.0425,
			48.8318
		],
		[
			"28315",
			"Revercourt",
			"28270",
			1.084,
			48.7209
		],
		[
			"78520",
			"Richebourg",
			"78550",
			1.6366,
			48.8223
		],
		[
			"78522",
			"Rochefort-en-Yvelines",
			"78730",
			1.9883,
			48.5853
		],
		[
			"28316",
			"Rohaire",
			"28340",
			.8515,
			48.6687
		],
		[
			"28317",
			"Roinville",
			"28700",
			1.7463,
			48.4449
		],
		[
			"78528",
			"Rolleboise",
			"78270",
			1.6105,
			49.0183
		],
		[
			"78530",
			"Rosay",
			"78790",
			1.6805,
			48.9149
		],
		[
			"78531",
			"Rosny-sur-Seine",
			"78710",
			1.6319,
			49.001
		],
		[
			"28321",
			"Rouvres",
			"28260",
			1.4871,
			48.8402
		],
		[
			"28322",
			"Rueil-la-Gadelière",
			"28270",
			.9763,
			48.7146
		],
		[
			"78536",
			"Sailly",
			"78440",
			1.8024,
			49.0389
		],
		[
			"28323",
			"Saint-Ange-et-Torçay",
			"28170",
			1.2257,
			48.6379
		],
		[
			"28324",
			"Saint-Arnoult-des-Bois",
			"28190",
			1.2616,
			48.4924
		],
		[
			"78537",
			"Saint-Arnoult-en-Yvelines",
			"78730",
			1.9422,
			48.5719
		],
		[
			"28325",
			"Saint-Aubin-des-Bois",
			"28300",
			1.3583,
			48.4655
		],
		[
			"28326",
			"Saint-Avit-les-Guespières",
			"28120",
			1.2716,
			48.2705
		],
		[
			"28327",
			"Saint-Bomer",
			"28330",
			.8264,
			48.1961
		],
		[
			"28329",
			"Saint-Christophe",
			"28200",
			1.366,
			48.1267
		],
		[
			"78545",
			"Saint-Cyr-l'École",
			"78210",
			2.0671,
			48.7996
		],
		[
			"28333",
			"Saint-Denis-des-Puits",
			"28240",
			1.1743,
			48.3928
		],
		[
			"28334",
			"Saint-Denis-Lanneray",
			"28200",
			1.292,
			48.0674
		],
		[
			"28335",
			"Saint-Éliph",
			"28240",
			1.0249,
			48.4507
		],
		[
			"28336",
			"Saint-Éman",
			"28120",
			1.2148,
			48.3225
		],
		[
			"78548",
			"Saint-Forget",
			"78720",
			1.9934,
			48.7104
		],
		[
			"28337",
			"Saint-Georges-sur-Eure",
			"28190",
			1.356,
			48.417
		],
		[
			"78550",
			"Saint-Germain-de-la-Grange",
			"78640",
			1.899,
			48.8337
		],
		[
			"78551",
			"Saint-Germain-en-Laye",
			"78100 78112",
			2.0938,
			48.899
		],
		[
			"28339",
			"Saint-Germain-le-Gaillard",
			"28190",
			1.2582,
			48.4228
		],
		[
			"78557",
			"Saint-Hilarion",
			"78125",
			1.7326,
			48.6202
		],
		[
			"78558",
			"Saint-Illiers-la-Ville",
			"78980",
			1.5381,
			48.9757
		],
		[
			"78559",
			"Saint-Illiers-le-Bois",
			"78980",
			1.5081,
			48.957
		],
		[
			"28341",
			"Saint-Jean-de-Rebervilliers",
			"28170",
			1.2513,
			48.6134
		],
		[
			"28342",
			"Saint-Jean-Pierre-Fixte",
			"28400",
			.8365,
			48.2929
		],
		[
			"78561",
			"Saint-Lambert",
			"78470",
			2.0199,
			48.7313
		],
		[
			"28343",
			"Saint-Laurent-la-Gâtine",
			"28210",
			1.5226,
			48.6932
		],
		[
			"28344",
			"Saint-Léger-des-Aubées",
			"28700",
			1.742,
			48.4099
		],
		[
			"78562",
			"Saint-Léger-en-Yvelines",
			"78610",
			1.7656,
			48.7211
		],
		[
			"28346",
			"Saint-Lubin-de-Cravant",
			"28270",
			1.0906,
			48.711
		],
		[
			"28347",
			"Saint-Lubin-de-la-Haye",
			"28410",
			1.5695,
			48.8194
		],
		[
			"28348",
			"Saint-Lubin-des-Joncherets",
			"28350",
			1.1927,
			48.7666
		],
		[
			"28349",
			"Saint-Lucien",
			"28210",
			1.6253,
			48.6487
		],
		[
			"28350",
			"Saint-Luperce",
			"28190",
			1.3138,
			48.436
		],
		[
			"28351",
			"Saint-Maixme-Hauterive",
			"28170",
			1.1806,
			48.5882
		],
		[
			"78564",
			"Saint-Martin-de-Bréthencourt",
			"78660",
			1.9284,
			48.5099
		],
		[
			"28352",
			"Saint-Martin-de-Nigelles",
			"28130",
			1.6107,
			48.6115
		],
		[
			"78565",
			"Saint-Martin-des-Champs",
			"78790",
			1.7186,
			48.8821
		],
		[
			"78567",
			"Saint-Martin-la-Garenne",
			"78520",
			1.6888,
			49.0404
		],
		[
			"28353",
			"Saint-Maur-sur-le-Loir",
			"28800",
			1.4172,
			48.1525
		],
		[
			"28354",
			"Saint-Maurice-Saint-Germain",
			"28240",
			1.0787,
			48.496
		],
		[
			"78571",
			"Saint-Nom-la-Bretèche",
			"78860",
			2.0213,
			48.8598
		],
		[
			"28355",
			"Saint-Ouen-Marchefroy",
			"28260",
			1.5312,
			48.8565
		],
		[
			"28357",
			"Saint-Piat",
			"28130",
			1.5847,
			48.5471
		],
		[
			"28358",
			"Saint-Prest",
			"28300",
			1.5309,
			48.4922
		],
		[
			"78576",
			"Saint-Rémy-l'Honoré",
			"78690",
			1.8817,
			48.7565
		],
		[
			"78575",
			"Saint-Rémy-lès-Chevreuse",
			"78470",
			2.0727,
			48.706
		],
		[
			"28359",
			"Saint-Rémy-sur-Avre",
			"28380",
			1.2396,
			48.7617
		],
		[
			"28360",
			"Saint-Sauveur-Marville",
			"28170",
			1.2803,
			48.5967
		],
		[
			"28362",
			"Saint-Victor-de-Buthon",
			"28240",
			.9674,
			48.4081
		],
		[
			"28332",
			"Sainte-Gemme-Moronval",
			"28500",
			1.4143,
			48.738
		],
		[
			"78569",
			"Sainte-Mesme",
			"78730",
			1.9609,
			48.5312
		],
		[
			"28331",
			"Saintigny",
			"28480",
			.985,
			48.3448
		],
		[
			"28363",
			"Sainville",
			"28700",
			1.8802,
			48.4152
		],
		[
			"28364",
			"Sancheville",
			"28800",
			1.5736,
			48.1908
		],
		[
			"28365",
			"Sandarville",
			"28120",
			1.3527,
			48.3491
		],
		[
			"28366",
			"Santeuil",
			"28700",
			1.7337,
			48.3878
		],
		[
			"28367",
			"Santilly",
			"28310",
			1.8759,
			48.1464
		],
		[
			"78586",
			"Sartrouville",
			"78500",
			2.1583,
			48.9411
		],
		[
			"28369",
			"Saulnières",
			"28500",
			1.2742,
			48.6585
		],
		[
			"78588",
			"Saulx-Marchais",
			"78650",
			1.8364,
			48.8382
		],
		[
			"28370",
			"Saumeray",
			"28800",
			1.3225,
			48.2502
		],
		[
			"28371",
			"Saussay",
			"28260",
			1.4136,
			48.8588
		],
		[
			"28372",
			"Senantes",
			"28210",
			1.5818,
			48.6524
		],
		[
			"78590",
			"Senlisse",
			"78720",
			1.9817,
			48.6868
		],
		[
			"28373",
			"Senonches",
			"28250",
			1.0337,
			48.5607
		],
		[
			"78591",
			"Septeuil",
			"78790",
			1.679,
			48.8926
		],
		[
			"28374",
			"Serazereux",
			"28170",
			1.4354,
			48.5967
		],
		[
			"28375",
			"Serville",
			"28410",
			1.4849,
			48.7671
		],
		[
			"78597",
			"Soindres",
			"78200",
			1.6749,
			48.9573
		],
		[
			"78601",
			"Sonchamp",
			"78120",
			1.8766,
			48.5764
		],
		[
			"28377",
			"Sorel-Moussel",
			"28260",
			1.3817,
			48.841
		],
		[
			"28378",
			"Souancé-au-Perche",
			"28400",
			.8563,
			48.2678
		],
		[
			"28379",
			"Soulaires",
			"28130",
			1.5872,
			48.5166
		],
		[
			"28380",
			"Sours",
			"28630",
			1.5981,
			48.4125
		],
		[
			"78605",
			"Tacoignières",
			"78910",
			1.6748,
			48.8358
		],
		[
			"28382",
			"Terminiers",
			"28140",
			1.7389,
			48.0841
		],
		[
			"78609",
			"Tessancourt-sur-Aubette",
			"78250",
			1.9193,
			49.0243
		],
		[
			"28383",
			"Theuville",
			"28150 28360",
			1.6011,
			48.336
		],
		[
			"28386",
			"Thimert-Gâtelles",
			"28170",
			1.2516,
			48.5685
		],
		[
			"28387",
			"Thiron-Gardais",
			"28480",
			.9943,
			48.3112
		],
		[
			"28388",
			"Thivars",
			"28630",
			1.4506,
			48.3799
		],
		[
			"78615",
			"Thiverval-Grignon",
			"78850",
			1.9177,
			48.8496
		],
		[
			"28389",
			"Thiville",
			"28200",
			1.3741,
			48.0257
		],
		[
			"78616",
			"Thoiry",
			"78770",
			1.7954,
			48.8651
		],
		[
			"28390",
			"Tillay-le-Péneux",
			"28140",
			1.7741,
			48.1602
		],
		[
			"78618",
			"Tilly",
			"78790",
			1.5729,
			48.8817
		],
		[
			"28391",
			"Toury",
			"28310",
			1.9367,
			48.1962
		],
		[
			"78620",
			"Toussus-le-Noble",
			"78117",
			2.1144,
			48.7459
		],
		[
			"28392",
			"Trancrainville",
			"28310",
			1.8613,
			48.2391
		],
		[
			"78621",
			"Trappes",
			"78190",
			1.9994,
			48.776
		],
		[
			"28393",
			"Tremblay-les-Villages",
			"28170",
			1.3794,
			48.6004
		],
		[
			"28394",
			"Tréon",
			"28500",
			1.323,
			48.6764
		],
		[
			"78624",
			"Triel-sur-Seine",
			"78510",
			2.0028,
			48.9809
		],
		[
			"28395",
			"Trizay-Coutretot-Saint-Serge",
			"28400",
			.8671,
			48.2925
		],
		[
			"28396",
			"Trizay-lès-Bonneval",
			"28800",
			1.335,
			48.1999
		],
		[
			"28397",
			"Umpeau",
			"28700",
			1.6706,
			48.476
		],
		[
			"28398",
			"Unverre",
			"28160",
			1.0917,
			48.198
		],
		[
			"28012",
			"Vald'Yerre",
			"28290",
			1.1228,
			48.0979
		],
		[
			"28400",
			"Varize",
			"28140",
			1.5149,
			48.0955
		],
		[
			"28401",
			"Vaupillon",
			"28240",
			.9931,
			48.4595
		],
		[
			"78638",
			"Vaux-sur-Seine",
			"78740",
			1.9635,
			49.0062
		],
		[
			"78640",
			"Vélizy-Villacoublay",
			"78140",
			2.1906,
			48.7828
		],
		[
			"28403",
			"Ver-lès-Chartres",
			"28630",
			1.4779,
			48.3836
		],
		[
			"78642",
			"Verneuil-sur-Seine",
			"78480",
			1.9755,
			48.9791
		],
		[
			"78643",
			"Vernouillet",
			"78540",
			1.9835,
			48.9726
		],
		[
			"28404",
			"Vernouillet",
			"28500",
			1.3555,
			48.7204
		],
		[
			"78646",
			"Versailles",
			"78000",
			2.1301,
			48.8012
		],
		[
			"78647",
			"Vert",
			"78930",
			1.6909,
			48.9391
		],
		[
			"28405",
			"Vert-en-Drouais",
			"28500",
			1.2915,
			48.7599
		],
		[
			"28407",
			"Vichères",
			"28480",
			.9117,
			48.2683
		],
		[
			"78653",
			"Vicq",
			"78490",
			1.8346,
			48.8152
		],
		[
			"78655",
			"Vieille-Église-en-Yvelines",
			"78125",
			1.8753,
			48.6702
		],
		[
			"28408",
			"Vierville",
			"28700",
			1.9144,
			48.3847
		],
		[
			"28409",
			"Vieuvicq",
			"28120",
			1.2139,
			48.2634
		],
		[
			"28410",
			"Villampuy",
			"28200",
			1.5098,
			48.0356
		],
		[
			"28411",
			"Villars",
			"28150",
			1.554,
			48.2296
		],
		[
			"28414",
			"Villebon",
			"28190",
			1.2078,
			48.3917
		],
		[
			"28330",
			"Villemaury",
			"28200",
			1.4705,
			48.0407
		],
		[
			"28415",
			"Villemeux-sur-Eure",
			"28210",
			1.4604,
			48.6746
		],
		[
			"78672",
			"Villennes-sur-Seine",
			"78670",
			1.9991,
			48.9405
		],
		[
			"78674",
			"Villepreux",
			"78450",
			2.0052,
			48.83
		],
		[
			"78677",
			"Villette",
			"78930",
			1.6926,
			48.9273
		],
		[
			"78681",
			"Villiers-le-Mahieu",
			"78770",
			1.7724,
			48.8605
		],
		[
			"28417",
			"Villiers-le-Morhier",
			"28130",
			1.5645,
			48.6186
		],
		[
			"78683",
			"Villiers-Saint-Frédéric",
			"78640",
			1.8913,
			48.8197
		],
		[
			"28418",
			"Villiers-Saint-Orien",
			"28800",
			1.4869,
			48.1328
		],
		[
			"78686",
			"Viroflay",
			"78220",
			2.1732,
			48.7997
		],
		[
			"28419",
			"Vitray-en-Beauce",
			"28360",
			1.422,
			48.2762
		],
		[
			"28421",
			"Voise",
			"28700",
			1.7053,
			48.4
		],
		[
			"78688",
			"Voisins-le-Bretonneux",
			"78960",
			2.0513,
			48.7587
		],
		[
			"28423",
			"Yermenonville",
			"28130",
			1.6199,
			48.5565
		],
		[
			"28424",
			"Yèvres",
			"28160",
			1.192,
			48.21
		],
		[
			"28425",
			"Ymeray",
			"28320",
			1.7006,
			48.5099
		],
		[
			"28426",
			"Ymonville",
			"28150",
			1.7488,
			48.2614
		]
	]
};
// src/calendriers.ts
var FIN = "2026-12-31";
var JOURS = {
	lun: "2026-01-05",
	mar: "2026-01-06",
	mer: "2026-01-07",
	jeu: "2026-01-08",
	ven: "2026-01-09",
	sam: "2026-01-10"
};
var VENDREDI = {
	"2026-05-01": "2026-05-02",
	"2026-12-25": "2026-12-26"
};
var NOTES = {
	ordures: "Couvercle vert ou gris",
	jaune: "Couvercle bleu ou jaune",
	verre: "Couvercle vert, marqué recyclage"
};
var ligne = (type, secteur, debut, intervalle) => ({
	type,
	secteur,
	debut,
	intervalle,
	confirmeJusque: FIN,
	note: NOTES[type],
	exceptions: (/* @__PURE__ */ new Date(debut + "T00:00:00Z")).getUTCDay() === 5 ? { ...VENDREDI } : {}
});
/** Ordures (jours de la semaine), tri (premier passage, une semaine sur deux) et verre (une semaine sur six). */
var zone = (ordures, tri, verre, secteur = "") => [
	...ordures.map((j) => ligne("ordures", secteur, JOURS[j], 7)),
	ligne("jaune", secteur, `2026-${tri}`, 14),
	ligne("verre", secteur, `2026-${verre}`, 42)
];
var simple = (...a) => ({ lignes: zone(...a) });
var parSecteur = (l) => ({
	secteurs: Object.keys(l),
	lignes: Object.entries(l).flatMap(([secteur, x]) => x.map((c) => ({
		...c,
		secteur
	})))
});
var SOURCES = {
	"78003": simple(["jeu"], "01-14", "02-10"),
	"78030": simple(["mer"], "01-06", "02-03"),
	"78164": simple(["mer"], "01-05", "01-22"),
	"78209": simple(["mar"], "01-05", "02-09"),
	"28140": parSecteur({
		"Épernon, cas général": zone(["mar"], "01-08", "01-07"),
		"Centre-ville et grands collectifs": [...zone(["mar", "ven"], "01-08", "01-07").filter((c) => c.type !== "jaune"), ligne("jaune", "", JOURS.jeu, 7)],
		"Route de Boulard et partie de la rue Normande": zone(["jeu"], "01-05", "02-04")
	}),
	"78269": simple(["lun"], "01-07", "01-26"),
	"78307": simple(["mer"], "01-09", "02-04"),
	"78077": simple(["jeu"], "01-09", "02-04"),
	"78486": parSecteur({
		"Zone 1": zone(["ven"], "01-12", "01-19"),
		"Zone 2": zone(["ven"], "01-12", "01-20")
	}),
	"78108": simple(["mer"], "01-05", "01-05"),
	"78407": simple(["jeu"], "01-09", "02-16"),
	"78464": simple(["mer"], "01-12", "01-27"),
	"78470": simple(["mer"], "01-07", "01-27"),
	"78497": simple(["mer"], "01-09", "02-02"),
	"78506": simple(["ven"], "01-07", "01-27"),
	"78516": simple(["jeu"], "01-05", "02-04"),
	"78517": parSecteur({
		"A - Bel Air, Racinay, Éveuses, Saint-Hubert": zone(["lun"], "01-14", "01-08"),
		"B - Centre-ville": [ligne("verre", "", "2026-01-09", 14)],
		"C - Groussay": zone(["mar"], "01-14", "02-05"),
		"D - Grenonvilliers, Beausoleil": zone(["jeu"], "01-14", "02-05"),
		"E - La Villeneuve, Champ de Course, Croisée des Bois": zone(["jeu"], "01-07", "01-22"),
		"F - La Clairière, Le Pâtis, Château Bazin": zone(["lun"], "01-07", "01-06"),
		"G - ZA du Bel Air, ZA du Pâtis, grands collectifs": [
			ligne("ordures", "", JOURS.mar, 7),
			ligne("ordures", "", JOURS.ven, 7),
			ligne("jaune", "", JOURS.mar, 7),
			ligne("verre", "", "2026-01-09", 14)
		],
		"H - La Louvière": zone(["jeu"], "01-14", "01-22")
	}),
	"78557": simple(["mer"], "01-07", "01-26"),
	"78562": simple(["lun"], "01-05", "02-02"),
	"78601": simple(["jeu"], "01-07", "01-13"),
	"78655": simple(["lun"], "01-12", "02-03")
};
var CALENDRIERS = Object.fromEntries(Object.entries(SOURCES).map(([code, c]) => [code, {
	secteurs: c.secteurs ?? ["Toute la commune"],
	collectes: c.lignes.map((l, i) => ({
		...l,
		id: `c${i + 1}`
	}))
}]));
// src/ramassages.ts
var releves = /* @__PURE__ */ new Map();
var poserReleve = (id, r) => void releves.set(id, r);
/** Secteurs du calendrier relevé, s'il y en a un. */
var secteursReleves = (id) => {
	const r = releves.get(id);
	return r?.collectes.length ? r.secteurs.length ? r.secteurs : ["Toute la commune"] : void 0;
};
/** Le relevé de la semaine, sinon le calendrier 2026 livré avec l'appli. */
function collectesDe(id) {
	const r = releves.get(id);
	return r?.collectes.length ? r.collectes : CALENDRIERS[id]?.collectes ?? [];
}
/** Fin d'année : seul le calendrier suivant est en ligne. Première date connue si elle est encore loin, sinon ''. */
function commenceLe(l, secteur, jour) {
	const o = l.filter((c) => c.type === "ordures" && c.intervalle === 7 && (!c.secteur || c.secteur === secteur)).map((c) => c.dates?.[0] ?? c.debut).sort();
	return o.length && o[0] > ajouterJours(jour, 7) ? o[0] : "";
}
// src/repertoire.ts
var INDEX = data_default.communes;
var details = /* @__PURE__ */ new Map();
var points = new Map(INDEX.map(([code, , cp, lon, lat]) => [code, {
	codesPostaux: cp.split(" "),
	lon,
	lat
}]));
var fiches = /* @__PURE__ */ new Map();
function fiche(id) {
	const p = points.get(id);
	if (!p) return void 0;
	let f = fiches.get(id);
	if (!f) fiches.set(id, f = {
		...p,
		hameaux: []
	});
	f.hameaux = details.get(id)?.hameaux ?? [];
	return f;
}
function poserDetail(id, d) {
	if (id === "78557") d = {
		...d,
		horaires: d.horaires.map((h) => h.jour === "Jeudi" ? {
			...h,
			heures: "15h30 à 17h"
		} : h)
	};
	details.set(id, d);
}
/** Toutes les communes connues, par ordre alphabétique. */
var REPERTOIRE = INDEX.map(([id, nom]) => ({
	id,
	nom,
	secteurs: CALENDRIERS[id]?.secteurs ?? ["Toute la commune"],
	horaires: [],
	adresse: "",
	tel: "",
	email: "",
	site: ""
}));
/** Le répertoire, complété par les fiches et les calendriers téléchargés. */
var fusionner = () => REPERTOIRE.map((r) => {
	const d = details.get(r.id), s = secteursReleves(r.id), c = s ? {
		...r,
		secteurs: s
	} : r;
	return d ? {
		...c,
		adresse: d.adresse,
		tel: d.tel,
		email: d.email,
		site: d.site,
		horaires: d.horaires
	} : c;
});
var norme = (s) => s.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase().replace(/[-'’]/g, " ").replace(/\bst(e?)\b/g, "saint$1").replace(/\s+/g, " ").trim();
// src/infos.ts
function distance(a, b) {
	const r = Math.PI / 180, x = (b.lon - a.lon) * r * Math.cos((a.lat + b.lat) / 2 * r), y = (b.lat - a.lat) * r;
	return 6371 * Math.hypot(x, y);
}
var enKm = (km) => km === null ? "" : km < 1 ? "moins de 1 km" : `${Math.round(km)} km`;
var cle = (s) => {
	let h = 5381;
	for (const c of s) h = (h * 33 ^ c.charCodeAt(0)) >>> 0;
	return "w" + h.toString(36);
};
var situer = (code, p, moi) => {
	const o = p ? {
		lon: p[0],
		lat: p[1]
	} : fiche(code);
	return o && moi ? distance(moi, o) : null;
};
var PAR = {
	site: "Vu sur le site de la commune",
	openagenda: "Vu sur OpenAgenda",
	datatourisme: "Annoncé par l'office de tourisme"
};
function sorties(evenements, nomDe, moi, jour) {
	return evenements.map((e) => ({
		id: cle(`${e.c || e.v}|${e.d}|${e.t}`),
		titre: e.t,
		date: e.d,
		fin: e.f,
		heure: e.h,
		lieu: e.l,
		texte: "",
		genre: e.g,
		commune: e.c ? nomDe(e.c) : e.v ?? "",
		code: e.c,
		km: situer(e.c, e.p, moi),
		url: e.u,
		par: PAR[e.s]
	})).filter((s) => (s.fin || s.date) >= jour).sort((a, b) => a.date.localeCompare(b.date) || a.heure.localeCompare(b.heure));
}
// src/visiter.ts
/** Les plus connus d'abord, dans le rayon demandé. */
var classer = (l, moi, rayon) => l.map((x) => ({
	...x,
	km: distance(moi, {
		lon: x.p[0],
		lat: x.p[1]
	})
})).filter((x) => x.km <= rayon).sort((a, b) => b.w - a.w);
// node_modules/@capacitor/core/dist/index.js
/*! Capacitor: https://capacitorjs.com/ - MIT License */
var ExceptionCode;
(function(ExceptionCode) {
	/**
	* API is not implemented.
	*
	* This usually means the API can't be used because it is not implemented for
	* the current platform.
	*/
	ExceptionCode["Unimplemented"] = "UNIMPLEMENTED";
	/**
	* API is not available.
	*
	* This means the API can't be used right now because:
	*   - it is currently missing a prerequisite, such as network connectivity
	*   - it requires a particular platform or browser version
	*/
	ExceptionCode["Unavailable"] = "UNAVAILABLE";
})(ExceptionCode || (ExceptionCode = {}));
var CapacitorException = class extends Error {
	constructor(message, code, data) {
		super(message);
		this.message = message;
		this.code = code;
		this.data = data;
	}
};
var getPlatformId = (win) => {
	var _a, _b;
	if (win === null || win === void 0 ? void 0 : win.androidBridge) return "android";
	else if ((_b = (_a = win === null || win === void 0 ? void 0 : win.webkit) === null || _a === void 0 ? void 0 : _a.messageHandlers) === null || _b === void 0 ? void 0 : _b.bridge) return "ios";
	else return "web";
};
var createCapacitor = (win) => {
	const capCustomPlatform = win.CapacitorCustomPlatform || null;
	const cap = win.Capacitor || {};
	const Plugins = cap.Plugins = cap.Plugins || {};
	const getPlatform = () => {
		return capCustomPlatform !== null ? capCustomPlatform.name : getPlatformId(win);
	};
	const isNativePlatform = () => getPlatform() !== "web";
	const isPluginAvailable = (pluginName) => {
		const plugin = registeredPlugins.get(pluginName);
		if (plugin === null || plugin === void 0 ? void 0 : plugin.platforms.has(getPlatform())) return true;
		if (getPluginHeader(pluginName)) return true;
		return false;
	};
	const getPluginHeader = (pluginName) => {
		var _a;
		return (_a = cap.PluginHeaders) === null || _a === void 0 ? void 0 : _a.find((h) => h.name === pluginName);
	};
	const handleError = (err) => win.console.error(err);
	const registeredPlugins = /* @__PURE__ */ new Map();
	const registerPlugin = (pluginName, jsImplementations = {}) => {
		const registeredPlugin = registeredPlugins.get(pluginName);
		if (registeredPlugin) {
			console.warn(`Capacitor plugin "${pluginName}" already registered. Cannot register plugins twice.`);
			return registeredPlugin.proxy;
		}
		const platform = getPlatform();
		const pluginHeader = getPluginHeader(pluginName);
		let jsImplementation;
		const loadPluginImplementation = async () => {
			if (!jsImplementation && platform in jsImplementations) jsImplementation = typeof jsImplementations[platform] === "function" ? jsImplementation = await jsImplementations[platform]() : jsImplementation = jsImplementations[platform];
			else if (capCustomPlatform !== null && !jsImplementation && "web" in jsImplementations) jsImplementation = typeof jsImplementations["web"] === "function" ? jsImplementation = await jsImplementations["web"]() : jsImplementation = jsImplementations["web"];
			return jsImplementation;
		};
		const createPluginMethod = (impl, prop) => {
			var _a, _b;
			if (pluginHeader) {
				const methodHeader = pluginHeader === null || pluginHeader === void 0 ? void 0 : pluginHeader.methods.find((m) => prop === m.name);
				if (methodHeader) {
					if (methodHeader.rtype === "promise") return (options) => cap.nativePromise(pluginName, prop.toString(), options);
					else return (options, callback) => cap.nativeCallback(pluginName, prop.toString(), options, callback);
				} else if (impl) return (_a = impl[prop]) === null || _a === void 0 ? void 0 : _a.bind(impl);
			} else if (impl) return (_b = impl[prop]) === null || _b === void 0 ? void 0 : _b.bind(impl);
			else throw new CapacitorException(`"${pluginName}" plugin is not implemented on ${platform}`, ExceptionCode.Unimplemented);
		};
		const createPluginMethodWrapper = (prop) => {
			let remove;
			const wrapper = (...args) => {
				const p = loadPluginImplementation().then((impl) => {
					const fn = createPluginMethod(impl, prop);
					if (fn) {
						const p = fn(...args);
						remove = p === null || p === void 0 ? void 0 : p.remove;
						return p;
					} else throw new CapacitorException(`"${pluginName}.${prop}()" is not implemented on ${platform}`, ExceptionCode.Unimplemented);
				});
				if (prop === "addListener") p.remove = async () => remove();
				return p;
			};
			wrapper.toString = () => `${prop.toString()}() { [capacitor code] }`;
			Object.defineProperty(wrapper, "name", {
				value: prop,
				writable: false,
				configurable: false
			});
			return wrapper;
		};
		const addListener = createPluginMethodWrapper("addListener");
		const removeListener = createPluginMethodWrapper("removeListener");
		const addListenerNative = (eventName, callback) => {
			const call = addListener({ eventName }, callback).then((callbackId) => callbackId);
			const remove = async () => {
				const callbackId = await call;
				await removeListener({
					eventName,
					callbackId
				});
			};
			const p = new Promise((resolve) => call.then(() => resolve({ remove })));
			p.remove = async () => {
				console.warn(`Using addListener() without 'await' is deprecated.`);
				await remove();
			};
			return p;
		};
		const proxy = new Proxy({}, { get(_, prop) {
			switch (prop) {
				case "$$typeof": return;
				case "toJSON": return () => ({});
				case "addListener": return pluginHeader ? addListenerNative : addListener;
				case "removeListener": return removeListener;
				default: return createPluginMethodWrapper(prop);
			}
		} });
		Plugins[pluginName] = proxy;
		registeredPlugins.set(pluginName, {
			name: pluginName,
			proxy,
			platforms: /* @__PURE__ */ new Set([...Object.keys(jsImplementations), ...pluginHeader ? [platform] : []])
		});
		return proxy;
	};
	if (!cap.convertFileSrc) cap.convertFileSrc = (filePath) => filePath;
	cap.getPlatform = getPlatform;
	cap.handleError = handleError;
	cap.isNativePlatform = isNativePlatform;
	cap.isPluginAvailable = isPluginAvailable;
	cap.registerPlugin = registerPlugin;
	cap.Exception = CapacitorException;
	cap.DEBUG = !!cap.DEBUG;
	cap.isLoggingEnabled = !!cap.isLoggingEnabled;
	return cap;
};
var initCapacitorGlobal = (win) => win.Capacitor = createCapacitor(win);
var Capacitor = /*#__PURE__*/ initCapacitorGlobal(typeof globalThis !== "undefined" ? globalThis : typeof self !== "undefined" ? self : typeof window !== "undefined" ? window : typeof global !== "undefined" ? global : {});
var registerPlugin = Capacitor.registerPlugin;
/**
* Base class web plugins should extend.
*/
var WebPlugin = class {
	constructor() {
		this.listeners = {};
		this.retainedEventArguments = {};
		this.windowListeners = {};
	}
	addListener(eventName, listenerFunc) {
		let firstListener = false;
		if (!this.listeners[eventName]) {
			this.listeners[eventName] = [];
			firstListener = true;
		}
		this.listeners[eventName].push(listenerFunc);
		const windowListener = this.windowListeners[eventName];
		if (windowListener && !windowListener.registered) this.addWindowListener(windowListener);
		if (firstListener) this.sendRetainedArgumentsForEvent(eventName);
		const remove = async () => this.removeListener(eventName, listenerFunc);
		return Promise.resolve({ remove });
	}
	async removeAllListeners() {
		this.listeners = {};
		for (const listener in this.windowListeners) this.removeWindowListener(this.windowListeners[listener]);
		this.windowListeners = {};
	}
	notifyListeners(eventName, data, retainUntilConsumed) {
		const listeners = this.listeners[eventName];
		if (!listeners) {
			if (retainUntilConsumed) {
				let args = this.retainedEventArguments[eventName];
				if (!args) args = [];
				args.push(data);
				this.retainedEventArguments[eventName] = args;
			}
			return;
		}
		listeners.forEach((listener) => listener(data));
	}
	hasListeners(eventName) {
		var _a;
		return !!((_a = this.listeners[eventName]) === null || _a === void 0 ? void 0 : _a.length);
	}
	registerWindowListener(windowEventName, pluginEventName) {
		this.windowListeners[pluginEventName] = {
			registered: false,
			windowEventName,
			pluginEventName,
			handler: (event) => {
				this.notifyListeners(pluginEventName, event);
			}
		};
	}
	unimplemented(msg = "not implemented") {
		return new Capacitor.Exception(msg, ExceptionCode.Unimplemented);
	}
	unavailable(msg = "not available") {
		return new Capacitor.Exception(msg, ExceptionCode.Unavailable);
	}
	async removeListener(eventName, listenerFunc) {
		const listeners = this.listeners[eventName];
		if (!listeners) return;
		const index = listeners.indexOf(listenerFunc);
		if (index !== -1) this.listeners[eventName].splice(index, 1);
		if (!this.listeners[eventName].length) this.removeWindowListener(this.windowListeners[eventName]);
	}
	addWindowListener(handle) {
		window.addEventListener(handle.windowEventName, handle.handler);
		handle.registered = true;
	}
	removeWindowListener(handle) {
		if (!handle) return;
		window.removeEventListener(handle.windowEventName, handle.handler);
		handle.registered = false;
	}
	sendRetainedArgumentsForEvent(eventName) {
		const args = this.retainedEventArguments[eventName];
		if (!args) return;
		delete this.retainedEventArguments[eventName];
		args.forEach((arg) => {
			this.notifyListeners(eventName, arg);
		});
	}
};
/******** END WEB VIEW PLUGIN ********/
/******** COOKIES PLUGIN ********/
/**
* Safely web encode a string value (inspired by js-cookie)
* @param str The string value to encode
*/
var encode = (str) => encodeURIComponent(str).replace(/%(2[346B]|5E|60|7C)/g, decodeURIComponent).replace(/[()]/g, escape);
/**
* Safely web decode a string value (inspired by js-cookie)
* @param str The string value to decode
*/
var decode = (str) => str.replace(/(%[\dA-F]{2})+/gi, decodeURIComponent);
var CapacitorCookiesPluginWeb = class extends WebPlugin {
	async getCookies() {
		const cookies = document.cookie;
		const cookieMap = {};
		cookies.split(";").forEach((cookie) => {
			if (cookie.length <= 0) return;
			let [key, value] = cookie.replace(/=/, "CAP_COOKIE").split("CAP_COOKIE");
			key = decode(key).trim();
			value = decode(value).trim();
			cookieMap[key] = value;
		});
		return cookieMap;
	}
	async setCookie(options) {
		try {
			const encodedKey = encode(options.key);
			const encodedValue = encode(options.value);
			const expires = options.expires ? `; expires=${options.expires.replace("expires=", "")}` : "";
			const path = (options.path || "/").replace("path=", "");
			const domain = options.url != null && options.url.length > 0 ? `domain=${options.url}` : "";
			document.cookie = `${encodedKey}=${encodedValue || ""}${expires}; path=${path}; ${domain};`;
		} catch (error) {
			return Promise.reject(error);
		}
	}
	async deleteCookie(options) {
		try {
			document.cookie = `${options.key}=; Max-Age=0`;
		} catch (error) {
			return Promise.reject(error);
		}
	}
	async clearCookies() {
		try {
			const cookies = document.cookie.split(";") || [];
			for (const cookie of cookies) document.cookie = cookie.replace(/^ +/, "").replace(/=.*/, `=;expires=${(/* @__PURE__ */ new Date()).toUTCString()};path=/`);
		} catch (error) {
			return Promise.reject(error);
		}
	}
	async clearAllCookies() {
		try {
			await this.clearCookies();
		} catch (error) {
			return Promise.reject(error);
		}
	}
};
registerPlugin("CapacitorCookies", { web: () => new CapacitorCookiesPluginWeb() });
/**
* Read in a Blob value and return it as a base64 string
* @param blob The blob value to convert to a base64 string
*/
var readBlobAsBase64 = async (blob) => new Promise((resolve, reject) => {
	const reader = new FileReader();
	reader.onload = () => {
		const base64String = reader.result;
		resolve(base64String.indexOf(",") >= 0 ? base64String.split(",")[1] : base64String);
	};
	reader.onerror = (error) => reject(error);
	reader.readAsDataURL(blob);
});
/**
* Normalize an HttpHeaders map by lowercasing all of the values
* @param headers The HttpHeaders object to normalize
*/
var normalizeHttpHeaders = (headers = {}) => {
	const originalKeys = Object.keys(headers);
	return Object.keys(headers).map((k) => k.toLocaleLowerCase()).reduce((acc, key, index) => {
		acc[key] = headers[originalKeys[index]];
		return acc;
	}, {});
};
/**
* Builds a string of url parameters that
* @param params A map of url parameters
* @param shouldEncode true if you should encodeURIComponent() the values (true by default)
*/
var buildUrlParams = (params, shouldEncode = true) => {
	if (!params) return null;
	return Object.entries(params).reduce((accumulator, entry) => {
		const [key, value] = entry;
		let encodedValue;
		let item;
		if (Array.isArray(value)) {
			item = "";
			value.forEach((str) => {
				encodedValue = shouldEncode ? encodeURIComponent(str) : str;
				item += `${key}=${encodedValue}&`;
			});
			item.slice(0, -1);
		} else {
			encodedValue = shouldEncode ? encodeURIComponent(value) : value;
			item = `${key}=${encodedValue}`;
		}
		return `${accumulator}&${item}`;
	}, "").substr(1);
};
/**
* Build the RequestInit object based on the options passed into the initial request
* @param options The Http plugin options
* @param extra Any extra RequestInit values
*/
var buildRequestInit = (options, extra = {}) => {
	const output = Object.assign({
		method: options.method || "GET",
		headers: options.headers
	}, extra);
	const type = normalizeHttpHeaders(options.headers)["content-type"] || "";
	if (typeof options.data === "string") output.body = options.data;
	else if (type.includes("application/x-www-form-urlencoded")) {
		const params = new URLSearchParams();
		for (const [key, value] of Object.entries(options.data || {})) params.set(key, value);
		output.body = params.toString();
	} else if (type.includes("multipart/form-data") || options.data instanceof FormData) {
		const form = new FormData();
		if (options.data instanceof FormData) options.data.forEach((value, key) => {
			form.append(key, value);
		});
		else for (const key of Object.keys(options.data)) form.append(key, options.data[key]);
		output.body = form;
		const headers = new Headers(output.headers);
		headers.delete("content-type");
		output.headers = headers;
	} else if (type.includes("application/json") || typeof options.data === "object") output.body = JSON.stringify(options.data);
	return output;
};
var CapacitorHttpPluginWeb = class extends WebPlugin {
	/**
	* Perform an Http request given a set of options
	* @param options Options to build the HTTP request
	*/
	async request(options) {
		const requestInit = buildRequestInit(options, options.webFetchExtra);
		const urlParams = buildUrlParams(options.params, options.shouldEncodeUrlParams);
		const url = urlParams ? `${options.url}?${urlParams}` : options.url;
		const response = await fetch(url, requestInit);
		const contentType = response.headers.get("content-type") || "";
		let { responseType = "text" } = response.ok ? options : {};
		if (contentType.includes("application/json")) responseType = "json";
		let data;
		let blob;
		switch (responseType) {
			case "arraybuffer":
			case "blob":
				blob = await response.blob();
				data = await readBlobAsBase64(blob);
				break;
			case "json":
				data = await response.json();
				break;
			default: data = await response.text();
		}
		const headers = {};
		response.headers.forEach((value, key) => {
			headers[key] = value;
		});
		return {
			data,
			headers,
			status: response.status,
			url: response.url
		};
	}
	/**
	* Perform an Http GET request given a set of options
	* @param options Options to build the HTTP request
	*/
	async get(options) {
		return this.request(Object.assign(Object.assign({}, options), { method: "GET" }));
	}
	/**
	* Perform an Http POST request given a set of options
	* @param options Options to build the HTTP request
	*/
	async post(options) {
		return this.request(Object.assign(Object.assign({}, options), { method: "POST" }));
	}
	/**
	* Perform an Http PUT request given a set of options
	* @param options Options to build the HTTP request
	*/
	async put(options) {
		return this.request(Object.assign(Object.assign({}, options), { method: "PUT" }));
	}
	/**
	* Perform an Http PATCH request given a set of options
	* @param options Options to build the HTTP request
	*/
	async patch(options) {
		return this.request(Object.assign(Object.assign({}, options), { method: "PATCH" }));
	}
	/**
	* Perform an Http DELETE request given a set of options
	* @param options Options to build the HTTP request
	*/
	async delete(options) {
		return this.request(Object.assign(Object.assign({}, options), { method: "DELETE" }));
	}
};
registerPlugin("CapacitorHttp", { web: () => new CapacitorHttpPluginWeb() });
/******** END HTTP PLUGIN ********/
/******** SYSTEM BARS PLUGIN ********/
/**
* Available status bar styles.
*/
var SystemBarsStyle;
(function(SystemBarsStyle) {
	/**
	* Light system bar content on a dark background.
	*
	* @since 8.0.0
	*/
	SystemBarsStyle["Dark"] = "DARK";
	/**
	* For dark system bar content on a light background.
	*
	* @since 8.0.0
	*/
	SystemBarsStyle["Light"] = "LIGHT";
	/**
	* The style is based on the device appearance or the underlying content.
	* If the device is using Dark mode, the system bars content will be light.
	* If the device is using Light mode, the system bars content will be dark.
	*
	* @since 8.0.0
	*/
	SystemBarsStyle["Default"] = "DEFAULT";
})(SystemBarsStyle || (SystemBarsStyle = {}));
/**
* Available system bar types.
*/
var SystemBarType;
(function(SystemBarType) {
	/**
	* The top status bar on both Android and iOS.
	*
	* @since 8.0.0
	*/
	SystemBarType["StatusBar"] = "StatusBar";
	/**
	* The navigation bar (or gesture bar on iOS) on both Android and iOS.
	*
	* @since 8.0.0
	*/
	SystemBarType["NavigationBar"] = "NavigationBar";
})(SystemBarType || (SystemBarType = {}));
var SystemBarsPluginWeb = class extends WebPlugin {
	async setStyle() {
		this.unavailable("not available for web");
	}
	async setAnimation() {
		this.unavailable("not available for web");
	}
	async show() {
		this.unavailable("not available for web");
	}
	async hide() {
		this.unavailable("not available for web");
	}
};
registerPlugin("SystemBars", { web: () => new SystemBarsPluginWeb() });
registerPlugin("Calendrier");
// node_modules/@capacitor/local-notifications/dist/esm/definitions.js
/**
* Day of the week. Used for scheduling notifications on a particular weekday.
*/
var Weekday;
(function(Weekday) {
	Weekday[Weekday["Sunday"] = 1] = "Sunday";
	Weekday[Weekday["Monday"] = 2] = "Monday";
	Weekday[Weekday["Tuesday"] = 3] = "Tuesday";
	Weekday[Weekday["Wednesday"] = 4] = "Wednesday";
	Weekday[Weekday["Thursday"] = 5] = "Thursday";
	Weekday[Weekday["Friday"] = 6] = "Friday";
	Weekday[Weekday["Saturday"] = 7] = "Saturday";
})(Weekday || (Weekday = {}));
registerPlugin("LocalNotifications", { web: () => import("./assets/web-DLouJccy.js").then((m) => new m.LocalNotificationsWeb()) });
// src/rubriques.ts
var RUBRIQUES = [
	{
		cle: "conseil",
		nom: "Conseil municipal",
		aide: "Élus, comptes rendus"
	},
	{
		cle: "demarches",
		nom: "Démarches",
		aide: "Papiers, état civil, élections",
		officiel: {
			nom: "Service-public",
			url: "https://www.service-public.gouv.fr/"
		}
	},
	{
		cle: "urbanisme",
		nom: "Urbanisme",
		aide: "PLU, cadastre et permis",
		officiel: {
			nom: "Géoportail de l'urbanisme",
			url: "https://www.geoportail-urbanisme.gouv.fr/"
		}
	},
	{
		cle: "publications",
		nom: "Bulletin municipal",
		aide: "Journal et publications"
	},
	{
		cle: "intercommunalite",
		nom: "Intercommunalité",
		aide: "Communauté de communes, syndicats"
	},
	{
		cle: "ecole",
		nom: "École et cantine",
		aide: "Menus, garderie, enfance"
	},
	{
		cle: "solidarite",
		nom: "Solidarité",
		aide: "CCAS, aînés, aides"
	},
	{
		cle: "salles",
		nom: "Salle des fêtes",
		aide: "Tarifs et réservation"
	},
	{
		cle: "transports",
		nom: "Transports",
		aide: "Bus, trains, cars scolaires"
	},
	{
		cle: "commerces",
		nom: "Commerces et artisans",
		aide: "Adresses près de chez vous"
	},
	{
		cle: "decouvrir",
		nom: "Découvrir la commune",
		aide: "Histoire, patrimoine, balades"
	}
];
// src/domaines.ts
var r = (zone, cle) => {
	const { nom, aide } = RUBRIQUES.find((x) => x.cle === cle);
	return {
		zone,
		cle,
		nom,
		aide
	};
};
[
	{
		zone: "ville",
		cle: "dechets",
		nom: "Ramassage des déchets",
		aide: "Jours de passage et rappels"
	},
	{
		zone: "ville",
		cle: "decheteries",
		nom: "Déchetteries",
		aide: "Horaires, accès, itinéraire"
	},
	{
		zone: "ville",
		cle: "alertes",
		nom: "Alertes",
		aide: "Météo, crues, restrictions d'eau"
	},
	{
		zone: "ville",
		cle: "actus",
		nom: "Actualités et travaux",
		aide: "Infos, coupures, circulation"
	},
	r("ville", "ecole"),
	{
		zone: "ville",
		cle: "mairie",
		nom: "Contacter la mairie",
		aide: "Horaires, téléphone, adresse"
	},
	{
		zone: "ville",
		cle: "signaler",
		nom: "Signaler un problème",
		aide: "Voirie, éclairage, dépôt sauvage"
	},
	{
		zone: "ville",
		cle: "suivies",
		nom: "Mes autres communes",
		aide: "Leurs infos et leurs sorties"
	},
	r("ville", "commerces"),
	{
		zone: "ville",
		cle: "associations",
		nom: "Associations",
		aide: "Clubs et activités"
	},
	r("ville", "transports"),
	r("ville", "salles"),
	r("ville", "conseil"),
	r("ville", "publications"),
	r("ville", "intercommunalite"),
	{
		zone: "tourisme",
		cle: "agenda",
		nom: "Agenda et sorties",
		aide: "Fêtes, brocantes, spectacles"
	},
	{
		zone: "tourisme",
		cle: "visiter",
		nom: "Top 5 à visiter",
		aide: "Les lieux les plus connus du coin"
	},
	{
		zone: "tourisme",
		cle: "cinema",
		nom: "Cinéma",
		aide: "Films et séances des salles du coin"
	},
	{
		zone: "tourisme",
		cle: "randos",
		nom: "Randos et balades",
		aide: "Par difficulté et par longueur"
	},
	{
		zone: "tourisme",
		cle: "baignade",
		nom: "Piscines et baignade",
		aide: "Piscines, plans d'eau, nautisme"
	},
	{
		zone: "tourisme",
		cle: "parcs",
		nom: "Parcs et attractions",
		aide: "Attractions, animaux, accrobranche"
	},
	{
		zone: "tourisme",
		cle: "laveries",
		nom: "Laveries",
		aide: "Pour laver son linge en vacances"
	},
	r("tourisme", "decouvrir"),
	{
		zone: "services",
		cle: "demarches",
		nom: "Démarches",
		aide: "Identité, permis, amendes, impôts"
	},
	{
		zone: "services",
		cle: "sante",
		nom: "Mes soignants",
		aide: "Médecin, dentiste, pharmacie"
	},
	{
		zone: "services",
		cle: "poste",
		nom: "Poste et relais colis",
		aide: "Bureau, consignes, points relais"
	},
	r("services", "urbanisme"),
	r("services", "solidarite"),
	{
		zone: "services",
		cle: "urgences",
		nom: "Numéros d'urgence",
		aide: "Samu, pompiers, police"
	}
].map((d) => d.cle).filter((k) => ![
	"visiter",
	"alertes",
	"signaler",
	"suivies",
	"laveries",
	"decheteries",
	"cinema"
].includes(k));
Capacitor.isNativePlatform();
Promise.resolve();
// node_modules/react/cjs/react-jsx-runtime.production.js
/**
* @license React
* react-jsx-runtime.production.js
*
* Copyright (c) Meta Platforms, Inc. and affiliates.
*
* This source code is licensed under the MIT license found in the
* LICENSE file in the root directory of this source tree.
*/
var require_react_jsx_runtime_production = /* @__PURE__ */ __commonJSMin(((exports) => {}));
(/* @__PURE__ */ __commonJSMin(((exports, module) => {
	module.exports = require_react_jsx_runtime_production();
})))();
/** Adresse publique du site (variable VITE_SITE à la compilation). Vide tant qu'il n'est pas en ligne : pas de lien mort. */
var SITE = "https://geny-agencement.github.io/mairia-donnees/";
/** Le message, prêt pour n'importe quelle appli : titre, détails, lien. Un lien qui n'en est pas un est retiré. */
var texteDe = ({ titre, lignes = [], url = "" }) => [
	titre,
	...lignes,
	/^https?:\/\//.test(url) ? url : "",
	`Vu sur KoiKan : ${SITE}`
].filter(Boolean).join("\n");
var maj$1 = (s) => s.charAt(0).toUpperCase() + s.slice(1);
var messageSortie = (s) => ({
	titre: s.titre,
	lignes: [maj$1(formatDate(s.date)) + (s.fin && s.fin !== s.date ? ` au ${formatDate(s.fin)}` : "") + (s.heure ? ` à ${formatHeure(s.heure)}` : ""), [.../* @__PURE__ */ new Set([s.lieu, s.commune])].filter(Boolean).join(", ")],
	url: s.url
});
// web/site.ts
var h = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
var maj = (s) => s.charAt(0).toUpperCase() + s.slice(1);
var sur = (u) => /^https?:\/\//.test(u) ? h(u) : "";
var slug = (nom) => norme(nom).replace(/œ/g, "oe").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
var de = (nom) => /^[aeiouyhéèêî]/i.test(nom) ? `d'${nom}` : /^Le /.test(nom) ? `du ${nom.slice(3)}` : /^Les /.test(nom) ? `des ${nom.slice(4)}` : `de ${nom}`;
var a = (nom) => /^Le /.test(nom) ? `au ${nom.slice(3)}` : /^Les /.test(nom) ? `aux ${nom.slice(4)}` : `à ${nom}`;
var ICONE = "<svg viewBox=\"0 0 24 24\" width=\"22\" height=\"22\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><circle cx=\"18\" cy=\"5\" r=\"2.700\"/><circle cx=\"6\" cy=\"12\" r=\"2.700\"/><circle cx=\"18\" cy=\"19\" r=\"2.700\"/><path d=\"M8.400 10.700l7.200-4.300M8.400 13.300l7.200 4.300\"/></svg>";
var SCRIPT = `<p class="dit" role="status"></p><script>{const d=document.querySelector('.dit');let t;const dire=s=>{d.textContent=s;clearTimeout(t);t=setTimeout(()=>d.textContent='',4000)};document.querySelectorAll('button[data-texte]').forEach(b=>{b.hidden=false;b.onclick=async()=>{const text=b.dataset.texte;if(navigator.share)try{await navigator.share({title:b.dataset.titre,text});return}catch(e){if(e.name==='AbortError')return}try{await navigator.clipboard.writeText(text);dire('Copié. Collez-le où vous voulez.')}catch{dire('Partage impossible dans ce navigateur.')}}})}<\/script>`;
var FETES = /loto|brocante|vide.?grenier|vide.?dressing|bric.à.brac|braderie|bourse aux|foire à tout|puces/i;
function pages({ codes, lire, complet, indexable, adresse, apk }) {
	const enLigne = !!adresse, jour = aujourdhui(), fichiers = [], donnees = /* @__PURE__ */ new Set([
		"demarches.json",
		"poste.json",
		"relais.json",
		"loisirs.json",
		"visiter.json",
		"randos.json"
	]), plan = [""];
	for (const c of codes) {
		const d = lire(`c/${c}.json`), r = lire(`collectes/${c}.json`);
		poserDetail(c, d);
		if (r) poserReleve(c, r);
	}
	const toutes = fusionner(), noms = new Map(toutes.map((c) => [c.id, c.nom])), communes = codes.map((c) => toutes.find((x) => x.id === c));
	const lieux = lire("visiter.json")?.lieux ?? [];
	const lien = (chemin, niveau) => "../".repeat(niveau) + chemin + (complet ? "index.html" : "") || "./";
	const appli = (c, niveau) => `${lien("appli/", niveau)}#${slug(c.nom)}-${c.id}`;
	const page = (chemin, titre, description, corps, donneesStructurees) => {
		const n = chemin.split("/").length - 1, racine = "../".repeat(n);
		if (chemin) plan.push(chemin);
		fichiers.push([`${chemin}index.html`, `<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${h(titre)}</title>${chemin ? "" : "\n<meta name=\"claude:search\" content=\"Site web de test de KoiKan, une appli pour les habitants : poubelles, mairie, sorties, brocantes et lieux à visiter, commune par commune. Fond jaune vif et cartes blanches.\">"}
<meta name="description" content="${h(description)}">
${indexable ? `<link rel="canonical" href="${adresse}/${chemin}">` : "<meta name=\"robots\" content=\"noindex\">"}
<meta property="og:title" content="${h(titre)}"><meta property="og:description" content="${h(description)}">
<link rel="icon" href="${racine}icone.svg"><link rel="stylesheet" href="${racine}site.css">
${donneesStructurees ? `<script type="application/ld+json">${JSON.stringify(donneesStructurees).replace(/</g, "\\u003c")}<\/script>` : ""}</head><body>
${corps}
<footer><div><p><b>KoiKan</b> est un service indépendant. Ce n'est pas le site officiel de la mairie.</p><p>Informations relevées le ${formatDate(jour, {
			day: "numeric",
			month: "long",
			year: "numeric"
		})} auprès des communes, des collecteurs, d'OpenAgenda et de DATAtourisme. En cas d'écart, la source fait foi.</p><p>Version d'essai, hébergée par GitHub Inc., 88 Colin P. Kelly Jr. Street, San Francisco, États-Unis. <a href="https://github.com/geny-agencement/mairia-donnees/issues" target="_blank" rel="noopener">Signaler une erreur</a></p><p>${communes.map((c) => `<a href="${lien(slug(c.nom) + "/", n)}">${h(c.nom)}</a>`).join(" ")}</p></div></footer>
${SCRIPT}
</body></html>
`]);
	};
	const tete = (sur, titre, sous, n, boutons = "") => `<header><div><a class="marque" href="${lien("", n)}"><img src="${"../".repeat(n)}logo.svg" alt="" width="36" height="36">KoiKan</a><p class="fil">${sur}</p><h1>${titre}</h1><p>${sous}</p>${boutons && `<div class="boutons">${boutons}</div>`}</div></header>`;
	const partage = (m, court = false) => `<button class="${court ? "mini" : "bouton clair"}" hidden data-titre="${h(m.titre)}" data-texte="${h(texteDe(m))}"${court ? ` aria-label="${h(`Partager : ${m.titre}`)}"` : ""}>${court ? ICONE : "Partager cette page"}</button>`;
	const quand = (d) => `<time datetime="${d}"><span>${formatDate(d, { weekday: "short" })}</span><b>${+d.slice(8)}</b><span>${formatDate(d, { month: "short" })}</span></time>`;
	const ligne = (s, ici) => `<li>${quand(s.date < jour ? jour : s.date)}<div><h3>${sur(s.url) ? `<a href="${sur(s.url)}" target="_blank" rel="noopener">${h(s.titre)}</a>` : h(s.titre)}</h3><p>${h([
		s.date < jour ? `jusqu'au ${formatDate(s.fin, {
			day: "numeric",
			month: "long"
		})}` : s.heure && formatHeure(s.heure),
		norme(s.lieu) === norme(s.commune) ? "" : s.lieu,
		s.code === ici ? "" : [s.commune, enKm(s.km)].filter(Boolean).join(", ")
	].filter(Boolean).join(" · "))}</p></div>${partage({
		titre: s.titre,
		lignes: messageSortie(s).lignes,
		url: s.url
	}, true)}</li>`;
	const resume = (s) => `${maj(formatDate(s.date, {
		weekday: "short",
		day: "numeric",
		month: "short"
	}))} : ${s.titre}, ${s.commune}`;
	const evenement = (s) => ({
		"@type": "Event",
		name: s.titre,
		startDate: s.heure ? `${s.date}T${s.heure}` : s.date,
		...s.fin ? { endDate: s.fin } : {},
		location: {
			"@type": "Place",
			name: s.lieu || s.commune,
			address: {
				"@type": "PostalAddress",
				addressLocality: s.commune,
				addressCountry: "FR"
			}
		},
		...s.url ? { url: s.url } : {}
	});
	for (const c of communes) {
		const s = slug(c.nom), moi = fiche(c.id), cp = moi.codesPostaux[0], zones = [.../* @__PURE__ */ new Set([...zonesAutour(moi, 50), ...zonesAutour(moi, 0)])];
		for (const d of [
			"c",
			"collectes",
			"actus",
			"associations",
			"permis"
		]) donnees.add(`${d}/${c.id}.json`);
		for (const z of zones) donnees.add(`evenements/${z}.json`);
		for (const z of zonesAutour(moi, 15)) {
			donnees.add(`commerces/${z}.json`);
			donnees.add(`sante/${z}.json`);
		}
		const l = sorties(zones.flatMap((z) => lire(`evenements/${z}.json`)?.evenements ?? []), (x) => noms.get(x) ?? "", moi, jour).filter((x) => x.genre !== "mairie" && x.km !== null);
		const sortie = l.filter((x) => x.km <= 15).filter((x) => x.date >= jour), fetes = l.filter((x) => x.km <= 30 && FETES.test(x.titre) && x.date >= jour);
		const secteurs = c.secteurs.length > 1, tous = collectesDe(c.id), bacs = secteurs ? [] : passages(tous, null, jour, 400).filter((x) => !x.aConfirmer), aVenir = bacs.slice(0, 4), tard = secteurs ? "" : commenceLe(tous, "", jour);
		const actus = (lire(`actus/${c.id}.json`)?.actus ?? []).slice(0, 5), assos = lire(`associations/${c.id}.json`)?.associations ?? [];
		const top = classer(lieux, moi, 15).slice(0, 5), releve = lire(`collectes/${c.id}.json`);
		const lienPoubelles = bacs.length >= 8;
		const moiMeme = (chemin, titre, lignes = []) => partage({
			titre,
			lignes,
			url: enLigne ? `${adresse}/${s}/${chemin}` : ""
		});
		const bouton = (texte, n) => `<a class="bouton" href="${appli(c, n)}">${texte}</a>`;
		page(`${s}/`, `${c.nom} (${cp}) : poubelles, mairie, sorties | KoiKan`, `${c.nom} au quotidien : ${bacs.length ? "jours de ramassage des poubelles, " : ""}horaires de la mairie, actualités, sorties et brocantes autour ${de(c.nom)}.`, tete(cp, h(c.nom), "Quoi, quand, près de chez vous.", 1, bouton(`Ouvrir ${h(c.nom)} dans KoiKan`, 1) + moiMeme("", `${c.nom} au quotidien : poubelles, mairie, sorties`)) + `<main>
${aVenir.length ? `<section class="large"><h2>Prochaines poubelles</h2><ul class="bacs">${aVenir.map((b) => `<li style="background:${BACS[b.type].fond};color:${BACS[b.type].texte}"><b>${h(maj(formatDate(b.date)))}</b><span>${h(BACS[b.type].nom)}</span></li>`).join("")}</ul>${lienPoubelles ? `<p><a href="${lien(`${s}/poubelles/`, 1)}">Tout le calendrier de ramassage</a></p>` : "<p>Le calendrier de la suite n’est pas encore publié.</p>"}</section>` : releve?.source ? `<section><h2>Poubelles</h2><p>Le ramassage est assuré par ${h(releve.source.n)}. Les jours dépendent souvent de l'adresse.</p><p><a href="${sur(releve.source.u)}" target="_blank" rel="noopener">Voir le calendrier officiel</a></p></section>` : ""}
<section><h2>Mairie ${h(de(c.nom))}</h2>${c.horaires.length ? `<dl>${c.horaires.map((x) => `<div><dt>${h(x.jour)}</dt><dd>${h(x.heures)}</dd></div>`).join("")}</dl>` : ""}<p>${h(c.adresse)}</p><p>${c.tel ? `<a href="tel:${h(c.tel.replace(/\s/g, ""))}">${h(c.tel)}</a>` : ""}${sur(c.site) ? ` <a href="${sur(c.site)}" target="_blank" rel="noopener">Site officiel</a>` : ""}</p></section>
${top.length ? `<section><h2>À visiter tout près</h2><ol>${top.map((x) => `<li><b>${h(x.n)}</b><br>${h(x.g)}, ${h(x.c)}, ${enKm(x.km)}</li>`).join("")}</ol></section>` : ""}
${sortie.length ? `<section class="large"><h2>Sorties autour ${h(de(c.nom))}</h2><ul class="liste">${sortie.slice(0, 6).map((x) => ligne(x, c.id)).join("")}</ul><p><a href="${lien(`${s}/sorties/`, 1)}">Toutes les sorties à moins de 15 km</a></p>${fetes.length > 2 ? `<p><a href="${lien(`${s}/brocantes-lotos/`, 1)}">Brocantes, vide-greniers et lotos</a></p>` : ""}</section>` : ""}
${actus.length ? `<section><h2>Actualités de la commune</h2><ul>${actus.map((x) => `<li><a href="${sur(x.u)}" target="_blank" rel="noopener">${h(x.t)}</a></li>`).join("")}</ul></section>` : ""}
${assos.length ? `<section><h2>${assos.length} associations</h2><p>${h([...new Set(assos.map((x) => x.k))].filter((k) => k !== "Autres").slice(0, 8).join(", "))}.</p><p><a href="${appli(c, 1)}">Les consulter dans KoiKan</a></p></section>` : ""}
</main>`, {
			"@context": "https://schema.org",
			"@type": "WebPage",
			name: `${c.nom} au quotidien`,
			about: {
				"@type": "City",
				name: c.nom,
				address: {
					"@type": "PostalAddress",
					postalCode: cp,
					addressCountry: "FR"
				}
			}
		});
		if (lienPoubelles) {
			const mois = /* @__PURE__ */ new Map();
			for (const b of bacs) mois.set(b.date.slice(0, 7), [...mois.get(b.date.slice(0, 7)) ?? [], b]);
			page(`${s}/poubelles/`, `Ramassage des poubelles ${a(c.nom)} (${cp}) : calendrier ${bacs.at(-1).date.slice(0, 4)}`, `Jours de passage ${a(c.nom)} : ${[...new Set(bacs.map((b) => BACS[b.type].nom.toLowerCase()))].join(", ")}. Prochain passage ${formatDate(bacs[0].date)}.`, tete(`<a href="${lien(`${s}/`, 2)}">${h(c.nom)}</a>`, `Ramassage des poubelles ${h(a(c.nom))}`, `Prochain passage : <b>${h(formatDate(bacs[0].date))}</b>, ${h(BACS[bacs[0].type].nom.toLowerCase())}.`, 2, bouton("Mettre les dates dans mon agenda", 2) + moiMeme("poubelles/", `Ramassage des poubelles ${a(c.nom)}`, bacs.slice(0, 4).map((b) => `${maj(formatDate(b.date))} : ${BACS[b.type].nom.toLowerCase()}`))) + `<main>${tard ? `<section class="large"><p>Dates connues à partir du ${formatDate(tard)}. D'ici là, gardez vos jours habituels.</p></section>` : ""}${[...mois].map(([m, l]) => `<section><h2>${h(maj(formatDate(m + "-01", {
				month: "long",
				year: "numeric"
			})))}</h2><ul class="mois">${l.map((b) => `<li><i style="background:${BACS[b.type].fond}"></i><b>${h(maj(formatDate(b.date, {
				weekday: "long",
				day: "numeric"
			})))}</b> ${h(BACS[b.type].nom)}</li>`).join("")}</ul></section>`).join("")}<section class="large"><p>${releve?.source ? `Calendrier relevé auprès de <a href="${sur(releve.source.u)}" target="_blank" rel="noopener">${h(releve.source.n)}</a>. ` : ""}En cas d'écart, le calendrier du collecteur fait foi.</p></section></main>`);
		}
		if (sortie.length > 2) page(`${s}/sorties/`, `Que faire autour ${de(c.nom)} : sorties et fêtes à moins de 15 km`, `${sortie.length} sorties annoncées autour ${de(c.nom)} : fêtes, spectacles, brocantes, sport. Relevé du ${formatDate(jour, {
			day: "numeric",
			month: "long"
		})}.`, tete(`<a href="${lien(`${s}/`, 2)}">${h(c.nom)}</a>`, `Que faire autour ${h(de(c.nom))} ?`, `${sortie.length} sorties annoncées à moins de 15 km.`, 2, bouton("Voir aussi plus loin dans KoiKan", 2) + moiMeme("sorties/", `Que faire autour ${de(c.nom)} ?`, sortie.slice(0, 5).map(resume))) + `<main><section class="large"><ul class="liste">${sortie.slice(0, 60).map((x) => ligne(x, c.id)).join("")}</ul></section></main>`, {
			"@context": "https://schema.org",
			"@graph": sortie.slice(0, 60).map(evenement)
		});
		if (fetes.length > 2) page(`${s}/brocantes-lotos/`, `Brocantes, vide-greniers et lotos autour ${de(c.nom)} (${cp})`, `Les prochaines brocantes, vide-greniers et lotos à moins de 30 km ${de(c.nom)}, avec les dates et le lien vers l'annonce.`, tete(`<a href="${lien(`${s}/`, 2)}">${h(c.nom)}</a>`, `Brocantes et lotos autour ${h(de(c.nom))}`, `${fetes.length} dates connues à moins de 30 km.`, 2, bouton("Les suivre dans KoiKan", 2) + moiMeme("brocantes-lotos/", `Brocantes et lotos autour ${de(c.nom)}`, fetes.slice(0, 8).map(resume))) + `<main><section class="large"><ul class="liste">${fetes.map((x) => ligne(x, c.id)).join("")}</ul></section></main>`, {
			"@context": "https://schema.org",
			"@graph": fetes.map(evenement)
		});
	}
	page("", "KoiKan : quoi, quand, près de chez vous", "Poubelles, mairie, école, sorties, brocantes et lotos : la vie de votre commune en un seul endroit, gratuitement et sans compte.", `<header class="accueil"><div><p class="marque"><img src="logo.svg" alt="" width="52" height="52">KoiKan</p><h1>Quoi, quand, près de chez vous</h1><p>Les poubelles de demain, les horaires de la mairie, la brocante de dimanche. Gratuit et sans compte.</p></div></header><main>
<section class="large"><h2>Votre commune</h2><ul class="communes">${communes.map((c) => `<li><a href="${lien(slug(c.nom) + "/", 0)}" data-nom="${h(c.nom)}" data-web="${appli(c, 0)}"><b>${h(c.nom)}</b><span>${h(fiche(c.id).codesPostaux[0])}</span></a></li>`).join("")}</ul><p>Version d'essai limitée à ${communes.length} communes.</p></section>
<section class="large choisir" id="choisir" hidden><h2>Comment voulez-vous suivre <span id="ville"></span> ?</h2><div class="choix">
<a id="web" href="${lien("appli/", 0)}"><b>Sur le web</b><span>Tout de suite, sans rien installer</span></a>
<a id="android" href="${h(apk || "#choisir")}" data-pret="${apk ? 1 : ""}"><b>Avec l'appli Android</b><span>${apk ? "Avec un rappel la veille des poubelles" : "Bientôt disponible"}</span></a></div>
<p id="aide" role="status" hidden></p><p><a id="fiche" href="./">Voir seulement la page de la commune</a></p></section>
<script>{const $=i=>document.getElementById(i),l=[...document.querySelectorAll('.communes a')],android=/Android/i.test(navigator.userAgent);l.forEach(a=>{a.setAttribute('role','button');a.setAttribute('aria-pressed','false');a.onclick=e=>{if(e.ctrlKey||e.metaKey)return;e.preventDefault();l.forEach(x=>x.setAttribute('aria-pressed',x===a));$('ville').textContent=a.dataset.nom;$('web').href=a.dataset.web;$('fiche').href=a.getAttribute('href');$('choisir').hidden=false;$('aide').hidden=true;$('choisir').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'nearest'})};a.onkeydown=e=>{if(e.key===' '){e.preventDefault();a.click()}}});$('android').onclick=e=>{const p=$('aide');p.hidden=false;if(!e.currentTarget.dataset.pret){e.preventDefault();p.textContent="L'appli Android n'est pas encore ouverte au public. En attendant, tout est sur le web."}else if(android)p.textContent="Le téléchargement démarre. Ouvrez ensuite le fichier koikan.apk : Android vous demande de confirmer l'installation.";else{e.preventDefault();p.textContent="L'appli s'installe sur un téléphone Android. Ouvrez cette page depuis ce téléphone, ou choisissez « Sur le web »."}}}<\/script>
<section><h2>Sur le site</h2><p>Tout se consulte sans rien installer : ramassages, actualités, sorties, soignants, commerces, randonnées, urbanisme.</p></section>
<section><h2>Dans l'appli Android</h2><p>La même chose, avec un rappel la veille du passage des poubelles et avant vos sorties.</p></section></main>`);
	fichiers.push(["robots.txt", indexable ? `User-agent: *\nAllow: /\nSitemap: ${adresse}/sitemap.xml\n` : "User-agent: *\nDisallow: /\n"]);
	if (indexable) fichiers.push(["sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${plan.map((p) => `<url><loc>${adresse}/${p}</loc><lastmod>${jour}</lastmod></url>`).join("")}</urlset>\n`]);
	return {
		fichiers,
		donnees: [...donnees]
	};
}
export { pages, slug, WebPlugin as t };
