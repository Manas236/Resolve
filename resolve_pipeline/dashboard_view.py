"""Server-rendered Resolve dashboard pages."""
from html import escape
from pathlib import Path


PAGES = ("Review", "Make", "Queue", "Libraries", "Quotes", "Sources", "Settings", "Performance", "Logs")


def document(body):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Resolve</title><script src="/static/dashboard.js" defer></script>'
            '<link rel="stylesheet" href="/static/dashboard.css"></head><body>'
            + body + '</body></html>')


def layout(page, status, content, token, logout):
    nav = "".join(f'<a href="/{name.lower()}"'
                  f'{""" aria-current="page" """ if name == page else ""}>{name}</a>' for name in PAGES)
    return document(
        '<aside class="sidebar"><a class="brand" href="/review"><span>R</span> Resolve</a>'
        f'<nav aria-label="Dashboard">{nav}</nav><footer><button type="button" id="theme">Switch theme</button>'
        f'{logout}</footer></aside><div class="workspace">{status}<main id="pipeline" '
        f'data-page="{page.lower()}" data-token="{token}"><h1>{page}</h1>{content}</main></div>'
        '<p id="feedback" role="status" aria-live="polite"></p>'
    )


def status_bar(pipeline, form, zone):
    settings = pipeline.settings()
    slots = settings["posting_slots"].split(",")[:int(settings["volume"])]
    running = pipeline.running
    count = sum(state == "review" for _, state, _ in pipeline.list_reels())
    return (f'<header id="status-bar"><span class="state {"online" if running else ""}">'
            f'<i></i>Runner {"running" if running else "stopped"}</span>'
            f'<span>Today <strong>{escape(" · ".join(slots))}</strong> {escape(zone)}</span>'
            f'<span><strong>{count}</strong> pending approval</span>'
            + (form("stop", "", "Stop runner") if running else form("start", "", "Start runner")) + '</header>')


def empty(message):
    return f'<p class="empty">{message}</p>'


def asset_field(asset_id):
    return f'<input type="hidden" name="id" value="{asset_id}">'


def music_plan_section(pipeline):
    """Text mood mix, eligible songs per family and 7-day shortfalls (see music_plan)."""
    from . import music_plan
    from .quotes import APPROVED, genre_catalog
    states = pipeline.quote_states()
    approved = [q for q in genre_catalog().values() if states.get(q["id"]) in APPROVED]
    if not pipeline.prepare_moods(approved):
        return '<section><h3>Music for the next 7 days</h3><p>Checking approved text moods in the background. Refresh shortly.</p></section>'
    plan = music_plan.summary(pipeline)
    mix, songs = plan["mix"], plan["songs"]
    texts = (f"Approved texts: {mix.get('quiet', 0)} quiet ({100 * plan['shares']['quiet']:.0f}%), "
             f"{mix.get('intense', 0)} intense" + (f", {mix['unclassified']} unclassified" if mix.get("unclassified") else "")
             + ". F1 speeches are not counted.")
    families = " · ".join(f"{f.title()}: {songs.get(f, 0)} eligible songs, need {plan['need'][f]} for 7 days, library target {plan['targets'][f]}"
                          for f in music_plan.FAMILIES)
    other = ", ".join(f"{n} {label}" for label, n in songs.items() if label not in music_plan.FAMILIES)
    warnings = "".join(f'<p class="error">{escape(w)}</p>' for w in plan["warnings"])
    return (f'<section><h3>Music for the next 7 days</h3><p>{escape(texts)}</p><p>{escape(families)}</p>'
            + (f'<p class="muted">Not counted: {escape(other)}.</p>' if other else "") + warnings + "</section>")


def review(pipeline, form):
    editorial = pipeline.editorial()
    video_texts = pipeline.video_texts()
    decisions = pipeline.music_decisions()
    overridden = getattr(pipeline.reel_builder, "hook", "") or getattr(pipeline.reel_builder, "quote", "")
    warning = ('<p class="badge">On-screen text override enabled. The generator is bypassed for affected reels.</p>'
               if isinstance(overridden, str) and overridden else '')
    cards = []
    for reel_id, state, error, source, format_id, song, production in pipeline.reel_details():
        field = asset_field(reel_id)
        caption, tags = editorial.get(reel_id, ("", ""))
        media = (f'<video controls playsinline preload="none" src="/reel/{reel_id}"></video>'
                 if (pipeline.directory / f"{reel_id}.mp4").is_file() else
                 '<div class="no-media">Preview unavailable</div>')
        actions = ""
        if state == "review":
            actions += form("approve", field, "Approve") + form("reject", field, "Reject")
        if state in ("review", "rejected", "failed", "queued", "skipped"):
            if state != "queued":
                actions += form("regenerate", field, "Regenerate")
            actions += form("delete", field, "Delete")
        edit = ""
        if reel_id in editorial:
            edit = '<details><summary>Edit caption</summary>' + form(
                "edit", field + f'<label>Caption<textarea name="caption">{escape(caption)}</textarea></label>'
                f'<label>Hashtags<input name="hashtags" value="{escape(tags)}"></label>',
                "Save caption and hashtags") + '</details>'
        if reel_id in video_texts and format_id in {"L", "P", "F4"}:
            text = video_texts[reel_id]
            edit += f"<blockquote>{escape(' '.join([text['hook'], *text['lines']]))}</blockquote>"
            if text.get("speaker"):
                edit += f'<a href="{escape(text.get("url", ""))}">{escape(text["speaker"])}</a>'
        elif reel_id in video_texts:
            text = video_texts[reel_id]
            hook = escape(text["hook"])
            lines = escape("\n".join(text["lines"]))
            edit += '<details open><summary>On-screen text</summary>' + form(
                "edit-video-text", field + f'<label>On-screen copy<textarea name="hook" required>{hook}</textarea></label>'
                + (f'<label>Lines (one per row)<textarea name="lines" required>{lines}</textarea></label>'
                   if format_id in {"F2", "F4"} else ""), "Save text and render for review") + '</details>'
        if reel_id in decisions:
            decision = decisions[reel_id]
            music = decision.get("song_tags", {})
            edit += (f'<p><strong>Text mood</strong> {escape(decision["mood"])} ({decision["energy"]:.2f})'
                     f' · <strong>Song mood</strong> {escape(music.get("mood", "No match"))}')
            if music:
                edit += f' ({music["energy"]:.2f}) · {escape(decision["song"])}'
                cut = ("structural cut, no replay data: " + decision.get("cut_detail", "")
                       if decision.get("timestamp_method") == "structural_section"
                       else f"cut: {decision.get('timestamp_method') or 'unknown'}")
                via = {"playlist": "from a playlist feed", "seed_list": "from the seed list",
                       "article": "from an article", "pin": "pinned"}.get(decision.get("discovered_via"), "")
                edit += f' · <span class="badge">{escape(cut)}</span>' + (f' <span class="badge">{escape(via)}</span>' if via else "")
            edit += '</p>'
            if not decision.get("blocked"):
                edit += f'<p>{escape(decision["reason"])}</p>'
            edit += ('<details><summary>Music and footage match</summary>'
                     f'<p>{escape(decision.get("transcript", ""))}</p>'
                     f'<p>{escape(decision.get("passage_reason", ""))} {escape(decision.get("footage_reason", ""))}</p>'
                     f'<p>{escape(music.get("mood_source", ""))} {escape(decision.get("timestamp_method") or "")}</p></details>')
        cards.append(
            f'<article class="card reel-card" tabindex="0" data-reel="{reel_id}" data-state="{state}">'
            f'{media}<div><span class="badge">{escape(format_id or "Local preview")}</span> '
            f'<span class="badge">{escape(state)}</span>'
            + ('' if production else '<span class="badge bad">Placeholder / test</span>')
            + f'<h2>Reel {reel_id}</h2>'
            f'<dl><dt>Clip</dt><dd>{escape(Path(source).name)}</dd>'
            f'<dt>Song</dt><dd>{escape(Path(song).name) if song else "—"}</dd></dl>'
            f'<p>{escape(caption or "No caption yet.")}</p><p>{escape(tags)}</p>'
            f'<p class="error">{escape(error or "")}</p>{edit}<div class="actions">{actions}</div></div></article>'
        )
    notice = '<p class="badge">Placeholder / test media never enters the posting queue.</p>'
    return (warning + notice + music_plan_section(pipeline) + '<p class="muted">J / K Navigate · A Approve · R Reject · G Regenerate</p>'
            '<div class="review-grid">' + ("".join(cards) or empty("Make a reel to start reviewing.")) + '</div>')


def queue(pipeline, form, zone):
    ids = pipeline.posting_queue()
    if not ids:
        return empty("Approved reels will appear here.")
    slots = pipeline.settings()["posting_slots"].split(",")[:int(pipeline.settings()["volume"])]
    rows = []
    for index, reel_id in enumerate(ids):
        rows.append(f'<li class="card queue-row" draggable="true" data-id="{reel_id}">'
                    f'<span class="grip" aria-hidden="true">⠿</span><video muted preload="metadata" '
                    f'src="/reel/{reel_id}#t=0.1"></video><strong>Reel {reel_id}</strong>'
                    f'<span class="slot">{escape(slots[index] + " " + zone) if index < len(slots) else "Later"}</span>'
                    '<button type="button" data-move="-1" aria-label="Move up">↑</button>'
                    '<button type="button" data-move="1" aria-label="Move down">↓</button></li>')
    return ('<p class="muted">Drag reels or use the arrow buttons, then save the order.</p>'
            f'<ol id="queue-list" data-slots="{escape(",".join(slots))}" data-zone="{escape(zone)}">' + "".join(rows) + '</ol>' +
            form("reorder", f'<input type="hidden" name="order" value="{",".join(map(str, ids))}">', "Save posting order"))


def libraries(pipeline, form):
    by_kind = {"song": [], "clip": [], "speech": []}
    for asset_id, path, kind, pinned, retired, peak in pipeline.library():
        media = (f'<video controls preload="metadata" playsinline src="/preview/{asset_id}#t=0.1"></video>'
                 if kind == "clip" else
                 (f'<canvas class="wave" data-src="/waveform/{asset_id}" aria-label="Song waveform"></canvas>' if kind == "song" else "") +
                 f'<audio controls preload="none" src="/preview/{asset_id}"></audio>')
        actions = ""
        if not retired:
            for action, label in (("pin", "Unpin" if pinned else "Pin"), ("retire", "Retire"),
                                  ("timestamp", "Detect timestamp")):
                actions += form("library-" + action, asset_field(asset_id), label)
        by_kind[kind].append(f'<article class="card">{media}<h3>{escape(Path(path).name)}</h3>'
                             f'<span class="badge">{"Retired" if retired else "Pinned" if pinned else "Active"}</span>'
                             f'<p>{f"Selected timestamp {peak:g}s" if peak is not None else "Timestamp not detected"}</p>'
                             f'<div class="actions">{actions}</div></article>')
    return "".join(f'<h2>{kind.title()}s</h2><div class="grid">'
                   + ("".join(cards) or empty(f"Add a {kind} to populate this library.")) + '</div>'
                   for kind, cards in by_kind.items())


def settings(pipeline, form, zone):
    values = pipeline.settings()
    slots = "".join(f'<label>Slot {i}<input data-slot type="time" required value="{escape(value)}">'
                    '<button type="button" data-remove-slot aria-label="Remove slot">×</button></label>'
                    for i, value in enumerate(values["posting_slots"].split(","), 1))
    modes = "".join(f'<label><input type="radio" name="mode" value="{value}" '
                    f'{"checked" if values["mode"] == value else ""}>{label}</label>'
                    for value, label in (("approval", "Require approval"), ("auto", "Auto-post")))
    weights = "".join(f'<label>{name}<input data-weight {"disabled" if "retired" in name else ""} type="range" min="0" max="100" value="{escape(value)}">'
                      f'<output>{escape(value)}</output></label>'
                      for name, value in zip(("F1", "F2 retired", "F3 retired", "F4 reveal", "P paragraph", "L one-liner"), values["format_weights"].split(",")))
    cadence = "".join(f'<option {"selected" if value == values["refresh_cadence"] else ""}>{value}</option>'
                     for value in ("weekly", "monthly"))
    from .caption_style import PRESETS, PREVIEW_DIR

    presets = "".join(f'<option value="{key}" {"selected" if key == values["caption_preset"] else ""}>{item[0]}</option>'
                      for key, item in PRESETS.items())
    previews = "".join(f'<article class="card"><h3>{item[0]}</h3>'
                       + (f'<video controls playsinline preload="metadata" src="/caption-preset/{key}"></video>'
                          if (PREVIEW_DIR / f"{key}.mp4").is_file() else "<p>Preview not generated yet.</p>")
                       + '</article>' for key, item in PRESETS.items())
    fields = (f'<input type="hidden" name="posting_slots" value="{escape(values["posting_slots"])}">'
              f'<input type="hidden" name="format_weights" value="{escape(values["format_weights"])}">'
              f'<fieldset><legend>Posting slots ({escape(zone)})</legend><div id="slots">{slots}</div>'
              '<button type="button" data-add-slot>Add slot</button></fieldset>'
              f'<label>Daily volume<input type="number" min="1" name="volume" value="{escape(values["volume"])}" required></label>'
              f'<fieldset><legend>Publishing</legend><div class="segmented">{modes}</div></fieldset>'
              f'<label>Refresh cadence<select name="refresh_cadence">{cadence}</select></label>'
              f'<label>Legacy F2/F3 caption preset<select name="caption_preset">{presets}</select></label>'
              f'<fieldset><legend>Format weights</legend>{weights}</fieldset><p class="inline-error" role="alert"></p>')
    return ('<div class="card settings">' + form("settings", fields, "Save settings")
            + '</div><h2>Legacy caption previews</h2><div class="grid caption-previews">' + previews + '</div>'
            + form("render-caption-presets", "", "Generate preset previews"))


def sources(pipeline, report, form, can_retest):
    summaries = report.get("provider_summary", {})
    rows = []
    configured = pipeline.sites()
    sites = dict.fromkeys(sorted(summaries), True) | configured
    for name, enabled in sites.items():
        stats = [row for row in summaries.get(name, {}).values() if row.get("observed", 0)]
        observed = sum(row["observed"] for row in stats)
        verified = sum(row.get("verified", 0) for row in stats)
        label = "Unmeasured" if not observed else "Working" if verified else "No successes"
        meter = (f'<meter min="0" max="{observed}" value="{verified}"></meter> {verified}/{observed}'
                 if observed else "Awaiting probe results")
        badge = "good" if verified else "bad" if observed else ""
        rows.append(f'<article class="card"><h2>{escape(name)}</h2>'
                    f'<span class="badge {badge}">{label}</span><p>{meter}</p>'
                    + (form("site-toggle", f'<input type="hidden" name="site" value="{escape(name)}">',
                            "Disable" if enabled else "Enable") if name in configured else '') + '</article>')
    return ((form("site-retest", "", "Write retest job") if can_retest else "")
            + '<div class="grid">' + ("".join(rows) or empty("No sources configured.")) + '</div>')


def logs(pipeline):
    rows = list(pipeline.recent_actions())
    rows += [("—", f"Reel {key}", error or "Render failed")
             for key, state, error in pipeline.list_reels() if state == "failed"]
    content = "".join(f'<tr class="{"failure" if outcome != "accepted" else ""}">'
                      + "".join(f'<td>{escape(str(value))}</td>' for value in (when, action, outcome)) + '</tr>'
                      for when, action, outcome in rows)
    return ('<h2>Logs and failures</h2><label>Filter logs<input id="log-filter" type="search"></label>'
            '<div class="table-wrap"><table><thead><tr><th>Time (UTC)</th><th>Action</th><th>Result</th></tr>'
            f'</thead><tbody id="log-rows">{content}</tbody></table></div>'
            + (empty("Dashboard actions and render failures will appear here.") if not rows else ""))

def quotes_page(pipeline, form, fields):
    from .quotes import genre_catalog
    states = pipeline.quote_states()
    filters = {key: fields.get(key, [""])[0].strip() for key in ("text", "speaker", "theme", "format")}
    controls = "".join(f'<label>{key.title()} <input name="{key}" value="{escape(value)}"></label>'
                       for key, value in filters.items())
    items = [f'<form method="get" action="/quotes">{controls}<button>Search</button></form>']
    from .sample_batch import inspect_batch
    from .quotes import APPROVED
    bank = genre_catalog()
    if pipeline.prepare_moods(q for q in bank.values() if states.get(q["id"]) in APPROVED):
        report, issues, _ = inspect_batch(pipeline)
    else:
        report, issues = [], ["Checking approved text moods in the background. Refresh for sample readiness."]
    items.append("<section><h3>Six-reel sample readiness</h3>" + "".join(
        f"<p>{escape(line)}</p>" for line in dict.fromkeys(report + (issues or ["Ready to render the six samples."]))) + "</section>")
    from .quotes import production_bank
    from .genre_rank import rankings
    from .poetry import reading_seconds
    shares, blockers = production_bank(bank, states)
    total = sum(shares.values())
    items.append(f"<section><h3>Production posting bank</h3><p>{len(shares)}/15 creators, maximum share 20%. "
                 + escape(" ".join(blockers) or "Ready for production.") + "</p><p>"
                 + escape(", ".join(f"@{name} {n}/{total} ({100*n/total:.1f}%)" for name,n in sorted(shares.items()))) + "</p></section>")
    ranks = rankings(list(bank.values()), getattr(pipeline.reel_builder, "gemini_key", None))
    for q in sorted(bank.values(), key=lambda row: (states.get(row["id"],"candidate") != "candidate", -ranks[row["id"]][0],row["id"])):
        if any(value.casefold() not in q[key].casefold() for key, value in filters.items() if key != "format"):
            continue
        if filters["format"] and filters["format"].upper() not in q["formats"]:
            continue
        state = states.get(q["id"], "candidate")
        field = f'<input type="hidden" name="id" value="{escape(q["id"])}">'
        items.append(f'<article><p>{escape(q["text"])}</p><a href="{escape(q["url"])}">'
                     f'{escape(q["speaker"])} · {escape(q["source"])}</a> · {state}')
        seconds = reading_seconds(q["text"], "P")
        score, reason, method = ranks[q["id"]]
        flag = " · explicit long approval required" if seconds > 35 and state != "long" else " · extended" if seconds > 25 else ""
        items.append(f"<p>Estimated {seconds:.1f}s{flag} · Genre {score}/100 ({method}): {escape(reason)}</p>")
        if q.get("views") is not None:
            items.append(f'<p>Source views at collection: {escape(str(q["views"]))}</p>')
        elif q.get("observed_views"):
            items.append(f'<p>Views in public discovery snapshot: {escape(str(q["observed_views"]))}</p>')
        if q.get("scores"):
            details = ", ".join(f"{key} {value}/5" for key, value in q["scores"].items())
            items.append(f'<p>{escape(details)} · {escape(str(q.get("reader", "")))}</p>')
        if "F4" in q["formats"] and isinstance(q.get("split"), int):
            setup, payoff = q["text"][:q["split"]], q["text"][q["split"]:]
            items.append(f'<p>F4 setup · {escape(setup)}</p><p>Reveal · {escape(payoff)}</p>')
        for target in (("long",) if seconds > 35 else ()) + (("active", "retired") if state == "candidate" else ("pinned", "retired", "active")):
            if target != state:
                items.append(form("quote-state", field + f'<input type="hidden" name="state" value="{target}">',
                                  {"long":"Approve this text as long","pinned":"Pin","retired":"Retire","active":"Approve"}[target]))
        items.append("</article>")
    return "".join(items)
