// Oculta los mensajes de confirmación a los 5 segundos.
document.addEventListener("DOMContentLoaded", function () {
  var mensajes = document.querySelector(".mensajes");
  if (mensajes) {
    setTimeout(function () { mensajes.style.display = "none"; }, 5000);
  }
});
