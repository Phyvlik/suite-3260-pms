// CIS 3260 Group 12 - Vivek Patel and Michelle Chavez
// shortcuts.js - keyboard shortcuts for the front desk.
// Extra skill: outside class - JavaScript.
//
//   B  new reservation      /  focus the search box
//   D  dashboard            T  tape chart
//   ?  show the shortcut list
//
// Shortcuts are ignored while typing in a box, so typing "b" in a
// guest's name never jumps to another page.

(function () {
  var body = document.body;
  var pages = {
    b: body.getAttribute("data-url-book"),
    d: body.getAttribute("data-url-dashboard"),
    t: body.getAttribute("data-url-tape")
  };
  var search = document.getElementById("global-search");
  var help = document.getElementById("shortcuts");

  function isTyping(element) {
    if (!element) {
      return false;
    }
    var tag = element.tagName;
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || element.isContentEditable;
  }

  document.addEventListener("keydown", function (event) {
    // Leave browser shortcuts like Ctrl+B alone
    if (event.ctrlKey || event.metaKey || event.altKey) {
      return;
    }

    if (isTyping(event.target)) {
      // Esc leaves the box so the shortcuts work again
      if (event.key === "Escape") {
        event.target.blur();
      }
      return;
    }

    // "?" is Shift + "/" on most keyboards, so check it first
    if (event.key === "?" || (event.key === "/" && event.shiftKey)) {
      event.preventDefault();
      help.togglePopover();
      return;
    }

    if (event.key === "/") {
      event.preventDefault();
      search.focus();
      search.select();
      return;
    }

    var page = pages[event.key.toLowerCase()];
    if (page) {
      event.preventDefault();
      window.location.href = page;
    }
  });
})();
