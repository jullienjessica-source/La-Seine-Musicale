/**
 * Veille concurrents J-1 – La Seine Musicale
 * Projet Apps Script lié au Google Sheet « Veille concurrents » (onglets « veille » et « prix »).
 * - doGet  : affiche le dashboard (web app).
 * - getData: renvoie les deux onglets au dashboard.
 * - doPost : remplace les onglets par de nouveaux CSV (mise à jour quotidienne).
 *   Protégé par un jeton : Paramètres du projet > Propriétés du script > JETON_MAJ.
 */
const ONGLETS = ['veille', 'prix'];

function doGet() {
  return HtmlService.createTemplateFromFile('Index').evaluate()
    .setTitle('Veille concurrents J-1')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function lireOnglet_(nom) {
  const sh = SpreadsheetApp.getActive().getSheetByName(nom);
  if (!sh) return [];
  const v = sh.getDataRange().getDisplayValues();
  const t = v.shift();
  return v.filter(r => r.join('') !== '').map(r => Object.fromEntries(t.map((k, i) => [k, r[i]])));
}

function getData() {
  const props = PropertiesService.getScriptProperties();
  return { veille: lireOnglet_('veille'), prix: lireOnglet_('prix'), maj: props.getProperty('DERNIERE_MAJ') || '' };
}

function ecrireCsv_(nom, csv) {
  const ss = SpreadsheetApp.getActive();
  const sh = ss.getSheetByName(nom) || ss.insertSheet(nom);
  const rows = Utilities.parseCsv(csv);
  const w = Math.max(...rows.map(r => r.length));
  const data = rows.map(r => r.concat(Array(w - r.length).fill('')));
  sh.clearContents();
  sh.getRange(1, 1, data.length, w).setNumberFormat('@').setValues(data);
  sh.setFrozenRows(1);
}

function doPost(e) {
  const body = JSON.parse(e.postData.contents);
  const jeton = PropertiesService.getScriptProperties().getProperty('JETON_MAJ');
  if (!jeton || body.jeton !== jeton) {
    return ContentService.createTextOutput(JSON.stringify({ ok: false, erreur: 'jeton' })).setMimeType(ContentService.MimeType.JSON);
  }
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    ONGLETS.forEach(n => { if (body[n]) ecrireCsv_(n, body[n]); });
    PropertiesService.getScriptProperties().setProperty('DERNIERE_MAJ', new Date().toISOString());
  } finally { lock.releaseLock(); }
  return ContentService.createTextOutput(JSON.stringify({ ok: true })).setMimeType(ContentService.MimeType.JSON);
}

/** Import manuel : déposez veille.csv et prix.csv dans Drive, mettez leurs ID ci-dessous, puis exécutez. */
function importerDepuisDrive() {
  const ids = { veille: 'ID_DU_FICHIER_veille.csv', prix: 'ID_DU_FICHIER_prix.csv' };
  ONGLETS.forEach(n => ecrireCsv_(n, DriveApp.getFileById(ids[n]).getBlob().getDataAsString('UTF-8')));
  PropertiesService.getScriptProperties().setProperty('DERNIERE_MAJ', new Date().toISOString());
}
