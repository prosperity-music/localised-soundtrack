const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const fs = require("fs");

const ROOT_DIR = path.resolve(__dirname, "..");
const SAAVN_API = "https://www.jiosaavn.com/api.php";
const YTM_API = "https://music.youtube.com/youtubei/v1";
const YTM_CTX = {
  client: { clientName: "WEB_REMIX", clientVersion: "1.20241201.01.00", hl: "en", gl: "IN" },
};

async function fetchJson(url, opts = {}) {
  const res = await fetch(url, {
    ...opts,
    headers: {
      "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
      ...(opts.headers || {}),
    },
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

ipcMain.handle("saavn:searchAlbums", async (_, query) => {
  const url = `${SAAVN_API}?__call=search.getAlbumResults&_format=json&_marker=0&api_version=4&ctx=web6dot0&q=${encodeURIComponent(query)}&n=10&p=1`;
  const data = await fetchJson(url);
  return (data.results || []).map(a => ({
    id: a.id,
    title: a.title || "",
    year: Number(a.year) || undefined,
    language: (a.language || "").toLowerCase(),
    music: a.more_info?.music || a.music || "",
    image: (a.image || "").replace("150x150", "500x500"),
    songCount: Number(a.more_info?.song_count || 0),
  }));
});

ipcMain.handle("saavn:getAlbum", async (_, albumId) => {
  const url = `${SAAVN_API}?__call=content.getAlbumDetails&_format=json&_marker=0&api_version=4&ctx=web6dot0&albumid=${encodeURIComponent(albumId)}`;
  const a = await fetchJson(url);
  const songs = (a.list || []).map(s => {
    const singers = (s.more_info?.artistMap?.singers || s.more_info?.artistMap?.primary_artists || [])
      .map(x => x.name)
      .filter(Boolean)
      .join(", ");
    return {
      title: s.title || "",
      singers: singers || s.subtitle || "",
      duration_sec: Number(s.more_info?.duration) || 0,
      language: (s.language || a.language || "").toLowerCase(),
      id: `jio_${s.id}`,
      cover_url: (s.image || a.image || "").replace("150x150", "500x500"),
    };
  });
  return {
    title: a.title || "",
    year: Number(a.year) || undefined,
    language: (a.language || "").toLowerCase(),
    music: a.more_info?.music || songs[0]?.singers || "",
    songs,
  };
});

ipcMain.handle("ytm:searchAlbums", async (_, query) => {
  const data = await fetchJson(`${YTM_API}/search?prettyPrint=false`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ context: YTM_CTX, query, params: "EgWKAQIYAEAG" }),
  });
  const tabs = data.contents?.tabbedSearchResultsRenderer?.tabs || [];
  const sections = tabs[0]?.tabRenderer?.content?.sectionListRenderer?.contents || [];
  const out = [];
  for (const sec of sections) {
    const items = sec.musicShelfRenderer?.contents || [];
    for (const it of items) {
      const r = it.musicResponsiveListItemRenderer;
      if (!r) continue;
      const browseId = r.navigationEndpoint?.browseEndpoint?.browseId;
      if (!browseId || !browseId.startsWith("MPREb_")) continue;
      const title = r.flexColumns?.[0]?.musicResponsiveListItemFlexColumnRenderer?.text?.runs?.[0]?.text || "";
      const subRuns = r.flexColumns?.[1]?.musicResponsiveListItemFlexColumnRenderer?.text?.runs || [];
      const subtitle = subRuns.map(x => x.text).join("");
      const thumbs = r.thumbnail?.musicThumbnailRenderer?.thumbnail?.thumbnails || [];
      out.push({
        browseId,
        title,
        subtitle,
        image: thumbs[thumbs.length - 1]?.url || "",
      });
    }
  }
  return out.slice(0, 10);
});

ipcMain.handle("ytm:getAlbum", async (_, browseId) => {
  const data = await fetchJson(`${YTM_API}/browse?prettyPrint=false`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ context: YTM_CTX, browseId }),
  });
  const header = data.contents?.twoColumnBrowseResultsRenderer?.tabs?.[0]?.tabRenderer?.content?.sectionListRenderer?.contents?.[0]?.musicResponsiveHeaderRenderer;
  const title = header?.title?.runs?.[0]?.text || "";
  const shelf = data.contents?.twoColumnBrowseResultsRenderer?.secondaryContents?.sectionListRenderer?.contents?.[0]?.musicShelfRenderer;
  const songs = [];
  for (const it of (shelf?.contents || [])) {
    const r = it.musicResponsiveListItemRenderer;
    if (!r) continue;
    const vid = r.playlistItemData?.videoId || r.overlay?.musicItemThumbnailOverlayRenderer?.content?.musicPlayButtonRenderer?.playNavigationEndpoint?.watchEndpoint?.videoId;
    if (!vid) continue;
    const stitle = r.flexColumns?.[0]?.musicResponsiveListItemFlexColumnRenderer?.text?.runs?.[0]?.text || "";
    const singers = (r.flexColumns?.[1]?.musicResponsiveListItemFlexColumnRenderer?.text?.runs || []).map(x => x.text).join("").split("•")[0].trim();
    songs.push({ title: stitle, singers, yt_id: vid });
  }
  return { title, songs };
});

function createWindow() {
  const win = new BrowserWindow({
    width: 1320,
    height: 860,
    backgroundColor: "#18182a",
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  const bundledHtml = path.join(__dirname, "index.html");
  const localHtml = path.join(ROOT_DIR, "index.html");
  if (fs.existsSync(bundledHtml)) win.loadFile(bundledHtml);
  else if (fs.existsSync(localHtml)) win.loadFile(localHtml);
  else win.loadURL("https://prosperity-music.github.io/localised-soundtrack/");
  win.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });
}

app.whenReady().then(createWindow);
app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
