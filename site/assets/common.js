// Shared header, footer, video link, affiliate links and calendar reminders.
(function () {
  const C = window.AIRDOCTER || {};
  const root = document.currentScript.src.replace(/assets\/common\.js.*$/, "");

  function header() {
    const h = document.createElement("header");
    h.className = "site";
    h.innerHTML = '<div class="wrap"><a class="brand" href="' + root + '">Air<span>Docter</span></a><nav>' +
      '<a href="' + root + '#tools">Tools</a>' +
      (C.youtubeChannel ? '<a href="' + C.youtubeChannel + '" rel="noopener">YouTube</a>' : "") + "</nav></div>";
    document.body.prepend(h);
  }

  function footer() {
    const f = document.createElement("footer");
    f.className = "site";
    f.innerHTML = '<div class="wrap">These tools give rough, educational estimates for homes. They are not a design, ' +
      "inspection or professional advice. For safety problems, gas smells, or anything electrical, call a licensed pro." +
      (C.amazonTag ? " As an Amazon Associate, AirDocter earns from qualifying purchases." : "") +
      "<br>&copy; " + new Date().getFullYear() + " AirDocter</div>";
    document.body.append(f);
  }

  // <div class="video" data-tool="ac-water"></div> shows a link to that tool's short when config has one.
  function videos() {
    document.querySelectorAll(".video[data-tool]").forEach(function (el) {
      const url = (C.videos || {})[el.dataset.tool];
      if (!url) return;
      el.innerHTML = '<div class="card"><b>Watch the 60-second explainer</b><br><a class="btn" href="' + url +
        '" rel="noopener">Watch on YouTube</a></div>';
      el.classList.add("on");
    });
  }

  // <a data-amazon="search words">text</a> becomes an Amazon search link with the affiliate tag.
  function amazon() {
    if (!C.amazonTag) return;
    document.querySelectorAll("[data-amazon]").forEach(function (a) {
      a.href = "https://www.amazon.com/s?k=" + encodeURIComponent(a.dataset.amazon) + "&tag=" + encodeURIComponent(C.amazonTag);
      a.rel = "sponsored noopener";
      a.target = "_blank";
    });
    document.querySelectorAll(".shop").forEach(function (el) { el.classList.add("on"); });
  }

  // Download a repeating all-day calendar reminder (.ics works in Google, Apple and Outlook calendars).
  window.airdocterReminder = function (title, details, firstDate, everyDays) {
    const esc = function (s) { return s.replace(/[\\,;]/g, "\\$&").replace(/\n/g, "\\n"); };
    const d = function (x) { return x.toISOString().slice(0, 10).replace(/-/g, ""); };
    const next = new Date(firstDate.getTime() + 86400000);
    const ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AirDocter//Reminders//EN", "BEGIN:VEVENT",
      "UID:" + Date.now() + "@airdocter", "DTSTAMP:" + d(new Date()) + "T000000Z",
      "DTSTART;VALUE=DATE:" + d(firstDate), "DTEND;VALUE=DATE:" + d(next),
      "RRULE:FREQ=DAILY;INTERVAL=" + Math.round(everyDays),
      "SUMMARY:" + esc(title), "DESCRIPTION:" + esc(details),
      "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([ics], { type: "text/calendar" }));
    a.download = title.toLowerCase().replace(/[^a-z0-9]+/g, "-") + ".ics";
    document.body.append(a); a.click(); a.remove();
  };

  window.addDays = function (n) { const t = new Date(); t.setHours(12, 0, 0, 0); return new Date(t.getTime() + n * 86400000); };
  window.fmtDate = function (x) { return x.toLocaleDateString(undefined, { weekday: "short", month: "long", day: "numeric", year: "numeric" }); };
  window.$ = function (id) { return document.getElementById(id); };

  // Recalculate whenever any input changes.
  window.liveCalc = function (fn) {
    document.querySelectorAll("input,select").forEach(function (el) { el.addEventListener("input", fn); el.addEventListener("change", fn); });
    fn();
  };

  document.addEventListener("DOMContentLoaded", function () { header(); footer(); videos(); amazon(); });
})();
