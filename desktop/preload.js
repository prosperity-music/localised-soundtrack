const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("desktopApi", {
  isDesktop: true,
  searchSaavn: q => ipcRenderer.invoke("saavn:searchAlbums", q),
  getSaavnAlbum: id => ipcRenderer.invoke("saavn:getAlbum", id),
  searchYtm: q => ipcRenderer.invoke("ytm:searchAlbums", q),
  getYtmAlbum: browseId => ipcRenderer.invoke("ytm:getAlbum", browseId),
});
