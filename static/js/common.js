function formatWon(n) {
  n = Number(n) || 0;
  return n.toLocaleString("ko-KR") + "원";
}

function formatDate(isoString) {
  if (!isoString) return "";
  return isoString.replace("T", " ").slice(0, 16);
}
