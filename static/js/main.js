const socket = io();

// Update hasil deteksi realtime
socket.on("new_detection", function(data) {
  const list = document.getElementById("deteksi-list");

  data.forEach(item => {
    const li = document.createElement("li");
    li.innerHTML = `
      <strong>${item.label}</strong> (confidence: ${item.score.toFixed(2)})<br>
      <a href="https://www.google.com/maps?q=${item.latitude},${item.longitude}" target="_blank">
        📍 Lihat lokasi di Maps
      </a>
    `;
    list.prepend(li);
  });
});

// Helper untuk konversi VAPID key
function urlBase64ToUint8Array(base64String) {
  const padding = "=".repeat((4 - base64String.length % 4) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

// Register service worker + subscribe push notification
Notification.requestPermission().then(function(permission) {
  if (permission === "granted") {
    navigator.serviceWorker.register("/static/sw.js").then(function(registration) {
      return registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(vapidPublicKey)
      });
    }).then(function(subscription) {
      return fetch("/subscribe", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(subscription)
      });
    }).catch(function(err) {
      console.error("⚠️ Push subscription gagal:", err);
    });
  }
});