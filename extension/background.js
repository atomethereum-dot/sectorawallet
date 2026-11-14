/* Sectora Wallet (extension): the toolbar button opens the wallet in Chrome's side panel, so it stays open while you browse. */
const openPanel = () => chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
chrome.runtime.onInstalled.addListener(openPanel);
chrome.runtime.onStartup.addListener(openPanel);
openPanel();
