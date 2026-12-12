/**
 * Endodontic Archive – Google Drive bridge
 * ----------------------------------------
 * Paste this file into a new Google Apps Script project (script.google.com)
 * while signed in as the owner of the Drive folder, then:
 *   Deploy ▸ New deployment ▸ Web app
 *     Execute as:      Me
 *     Who has access:  Anyone
 * Copy the Web app URL into the GitHub secret APPS_SCRIPT_URL.
 *
 * The GitHub Action calls this script to (1) list every PDF in the folder and its
 * sub-folders and (2) download the PDFs it has not indexed yet. Nothing is changed in Drive.
 */

// Script properties (Project Settings ▸ Script properties), kept out of the code because the repo is public:
//   FOLDER_ID = the id of the Drive folder with the PDFs (the part after /folders/ in its link)
const FOLDER_ID = PropertiesService.getScriptProperties().getProperty('FOLDER_ID');
//   KEY       = any long random text; put the same text in the GitHub secret APPS_SCRIPT_KEY
const KEY = PropertiesService.getScriptProperties().getProperty('KEY');

function doGet(e) {
  const p = (e && e.parameter) || {};
  if (!KEY || p.key !== KEY) return json_({ error: 'unauthorized' });
  try {
    if (p.action === 'list') return json_({ files: listPdfs_() });
    if (p.action === 'file') return json_(getPdf_(p.id));
    return json_({ ok: true, folder: DriveApp.getFolderById(FOLDER_ID).getName() });
  } catch (err) {
    return json_({ error: String(err) });
  }
}

/** Every PDF under the folder (recursive), with the name of the folder it sits in. */
function listPdfs_() {
  const out = [];
  const walk = (folder, folderName) => {
    const files = folder.getFilesByType(MimeType.PDF);
    while (files.hasNext()) {
      const f = files.next();
      out.push({
        id: f.getId(),
        name: f.getName(),
        folder: folderName,
        modified: f.getLastUpdated().toISOString(),
        size: f.getSize()
      });
    }
    const subs = folder.getFolders();
    while (subs.hasNext()) {
      const s = subs.next();
      walk(s, s.getName().trim());
    }
  };
  walk(DriveApp.getFolderById(FOLDER_ID), '');
  CacheService.getScriptCache().put('ids', JSON.stringify(out.map(f => f.id)), 1800);
  return out;
}

/** Base64 content of one PDF – only for files that are inside the folder. */
function getPdf_(id) {
  let ids = JSON.parse(CacheService.getScriptCache().get('ids') || 'null');
  if (!ids) ids = listPdfs_().map(f => f.id);
  if (ids.indexOf(id) === -1) return { error: 'not in folder' };
  const blob = DriveApp.getFileById(id).getBlob();
  return { id: id, data: Utilities.base64Encode(blob.getBytes()) };
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/** Run this once from the editor to grant Drive permission and check the folder. */
function test() {
  const files = listPdfs_();
  Logger.log(files.length + ' PDFs found, e.g. ' + (files[0] ? files[0].name : '—'));
}
