// Shows the next upcoming chapter event in the banner, the Events highlight,
// and the Chapter Updates card. Events come from assets/data/events.json,
// which a daily GitHub Action refreshes from the chapter Google Calendar.
// Once an event ends, the page moves on to the next one by itself.
(function () {
  const TZ = "America/Denver";
  const fmt = (d, opts) =>
    new Intl.DateTimeFormat("en-US", { timeZone: TZ, ...opts }).format(d);
  const time = (d) =>
    fmt(d, { hour: "numeric", minute: "2-digit" }).replace(" ", "").toLowerCase();
  const set = (sel, value, attr) =>
    document.querySelectorAll(sel).forEach((el) => {
      if (attr) el.setAttribute(attr, value);
      else el.textContent = value;
    });

  function render(ev) {
    const start = new Date(ev.start);
    const end = new Date(ev.end);
    const weekday = fmt(start, { weekday: "long" });
    const monthDay = fmt(start, { month: "long", day: "numeric" });
    const hours = `${time(start)}-${time(end)}`;
    const where = ev.location || "Location to be announced";

    set("[data-ne-title]", ev.title);
    set("[data-ne-month]", fmt(start, { month: "short" }));
    set("[data-ne-day]", fmt(start, { day: "numeric" }));
    set("[data-ne-monthday]", monthDay);
    set("[data-ne-longdate]", `${weekday}, ${monthDay}`);
    set("[data-ne-datetime]", ev.start, "datetime");
    set("[data-ne-hours]", hours);
    set("[data-ne-location]", where);
    set("[data-ne-summary]", `${hours} at ${where}.`);
    if (ev.url) set("[data-ne-link]", ev.url, "href");
  }

  function showNone() {
    set("[data-ne-title]", "Next event coming soon");
    set("[data-ne-summary]", "Check back soon or join the ListServe for announcements.");
    document.querySelectorAll("[data-ne-hide-if-none]").forEach((el) => (el.hidden = true));
  }

  fetch("assets/data/events.json", { cache: "no-cache" })
    .then((r) => r.json())
    .then((events) => {
      const now = Date.now();
      const next = events
        .filter((e) => new Date(e.end || e.start).getTime() > now)
        .sort((a, b) => new Date(a.start) - new Date(b.start))[0];
      next ? render(next) : showNone();
    })
    .catch(() => {}); // keep whatever is written in the HTML
})();
