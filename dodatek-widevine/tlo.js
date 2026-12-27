// Brave nie przyjmuje adresu swoich ustawien z linii polecen, wiec otwiera je ten dodatek (tylko w start.py widevine)
chrome.tabs.create({url:'brave://settings/extensions'});
