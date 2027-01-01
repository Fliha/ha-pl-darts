from datetime import date, datetime, timezone

from pl_darts.model import build_nights, compute_standings, parse_event, target_season


def ev(id_, ts, home, away, hs, as_, rnd, winner, night=16, season=2026, status="finished", bol=11):
    return {
        "id": id_,
        "startTimestamp": ts,
        "tournament": {"name": f"Premier League, Night {night}"},
        "season": {"year": str(season)},
        "roundInfo": {"name": rnd},
        "status": {"type": status},
        "winnerCode": winner,
        "homeTeam": {"name": home},
        "awayTeam": {"name": away},
        "homeScore": {"current": hs} if hs is not None else {},
        "awayScore": {"current": as_} if as_ is not None else {},
        "bestOfLegs": bol,
    }


# Avond 16 van 2026 (Sheffield), zoals SofaScore hem teruggaf
NIGHT16 = [
    ev(1, 1779387660, "Jonny Clayton", "Stephen Bunting", 3, 6, "Quarterfinals", 2),
    ev(2, 1779389280, "Gerwyn Price", "Gian Van Veen", 6, 2, "Quarterfinals", 1),
    ev(3, 1779390720, "Luke Littler", "Josh Rock", 6, 5, "Quarterfinals", 1),
    ev(4, 1779392520, "Luke Humphries", "Michael van Gerwen", 6, 5, "Quarterfinals", 1),
    ev(5, 1779394000, "Stephen Bunting", "Gerwyn Price", 6, 4, "Semifinals", 1),
    ev(6, 1779396000, "Luke Littler", "Luke Humphries", 6, 3, "Semifinals", 1),
    ev(7, 1779398000, "Luke Littler", "Stephen Bunting", 6, 2, "Final", 1),
]


def test_parse_event():
    m = parse_event(NIGHT16[0])
    assert m.home == "Jonny Clayton" and m.away == "Stephen Bunting"
    assert m.winner == "Stephen Bunting"
    assert m.title == "Jonny Clayton 3–6 Stephen Bunting"
    assert m.night_number == 16 and m.season == 2026
    assert m.start == datetime(2026, 5, 21, 18, 21, tzinfo=timezone.utc)
    assert parse_event({"foo": 1}) is None


def test_upcoming_has_no_winner_or_score():
    m = parse_event(ev(9, 1779387660, "A", "B", None, None, "Quarterfinals", None, status="notstarted"))
    assert m.winner is None and m.title == "A – B"


def test_standings_points():
    rows = compute_standings([parse_event(e) for e in NIGHT16])
    pts = {r["naam"]: r["punten"] for r in rows}
    assert pts["Luke Littler"] == 5
    assert pts["Stephen Bunting"] == 3
    assert pts["Gerwyn Price"] == 2 and pts["Luke Humphries"] == 2
    assert pts["Josh Rock"] == 0
    assert rows[0]["naam"] == "Luke Littler" and rows[0]["avonden_gewonnen"] == 1
    assert rows[0]["legsaldo"] == (6 + 6 + 6) - (5 + 3 + 2)
    assert len(rows) == 8


def test_playoff_matches_do_not_count():
    playoff = parse_event(ev(20, 1779990000, "Luke Littler", "Gerwyn Price", 10, 3, "Final", 1, night=17, bol=21))
    assert not playoff.is_league
    assert compute_standings([playoff]) == []


def test_schedule_without_matches():
    nights = build_nights(2027, [])
    assert len(nights) == 17
    first = nights[0]
    assert first.city == "Glasgow" and first.venue == "OVO Hydro"
    # 19:00 in Glasgow (wintertijd) = 19:00 UTC = 20:00 in Nederland
    assert first.start == datetime(2027, 2, 4, 19, 0, tzinfo=timezone.utc)
    rotterdam = nights[10]
    # zomertijd: 19:00 BST = 18:00 UTC
    assert rotterdam.city == "Rotterdam" and rotterdam.start.hour == 18
    assert nights[-1].title == "Play-offs"


def test_matches_attach_to_scheduled_night():
    # 4 februari 2027, 19:05 UTC
    m = parse_event(ev(30, int(datetime(2027, 2, 4, 19, 5, tzinfo=timezone.utc).timestamp()),
                       "Luke Littler", "Luke Humphries", None, None, "Quarterfinals", None,
                       night=1, season=2027, status="notstarted"))
    nights = build_nights(2027, [m])
    assert nights[0].matches == [m]
    assert m.night.venue == "OVO Hydro"
    assert nights[0].start == m.start


def test_target_season():
    assert target_season(date(2026, 10, 3)) == 2027
    assert target_season(date(2027, 3, 1)) == 2027


# --- Wikipedia als reservebron -------------------------------------------
from pathlib import Path

from pl_darts.wiki import parse_wikitext

WIKI_2026 = (Path(__file__).parent / "fixtures" / "wikipedia_2026.txt").read_text()


def test_wikipedia_full_season_matches_official_table():
    """Eindstand 2026 volgens Wikipedia: punten en volgorde moeten kloppen."""
    matches = parse_wikitext(WIKI_2026, 2026)
    assert len(matches) == 16 * 7 + 3
    rows = compute_standings(matches)
    got = [(r["naam"], r["punten"], r["avonden_gewonnen"]) for r in rows]
    assert got[:7] == [
        ("Luke Littler", 43, 6),
        ("Jonny Clayton", 34, 4),
        ("Luke Humphries", 27, 1),
        ("Gerwyn Price", 26, 2),
        ("Stephen Bunting", 18, 2),
        ("Michael van Gerwen", 18, 1),
        ("Gian van Veen", 18, 0),
    ]
    by_name = {r["naam"]: r for r in rows}
    # walkovers tellen niet als gespeelde partij (zelfde als Wikipedia)
    assert by_name["Luke Littler"]["partijen_gespeeld"] == 34
    assert by_name["Luke Littler"]["partijen_gewonnen"] == 24
    assert by_name["Michael van Gerwen"]["partijen_gespeeld"] == 25
    assert by_name["Gian van Veen"]["partijen_gespeeld"] == 27
    assert by_name["Jonny Clayton"]["legsaldo"] == 15


def test_wikipedia_walkover_and_playoffs():
    matches = parse_wikitext(WIKI_2026, 2026)
    wo = [m for m in matches if m.walkover]
    assert {(m.night_number, m.winner) for m in wo} == {
        (3, "Luke Littler"),
        (7, "Michael van Gerwen"),
    }
    final = [m for m in matches if m.night_number == 17 and m.round_name == "Final"][0]
    assert (final.home, final.home_score, final.away_score, final.winner) == (
        "Luke Littler", 11, 10, "Luke Littler"
    )
    assert not final.is_league


def test_wikipedia_draw_known_but_not_played():
    text = """===4 February – Night 1===
| RD1-team1   = {{PDCFlag|Luke Littler|avg=}}
| RD1-score1  =
| RD1-team2   = {{PDCFlag|Luke Humphries|avg=}}
| RD1-score2  =
| RD2-team1   =
| RD2-score1  =
"""
    matches = parse_wikitext(text, 2027)
    assert len(matches) == 1
    m = matches[0]
    assert m.status == "notstarted" and m.winner is None
    assert m.estimated_time
    assert m.start == datetime(2027, 2, 4, 19, 0, tzinfo=timezone.utc)


# --- WK -------------------------------------------------------------------
from pl_darts.wk import build_sessions, recent_sessions, parse_wk_schedule, still_in, wk_period, wk_target_season

WK_2026 = (Path(__file__).parent / "fixtures" / "wikipedia_wk_2026.txt").read_text()


def test_wk_schedule_parsing():
    ms = parse_wk_schedule(WK_2026, 2026)
    assert len(ms) == 16
    first = ms[0]
    assert (first.home, first.away, first.winner) == ("Kim Huybrechts", "Arno Merk", "Arno Merk")
    assert first.round_nl == "Ronde 1" and first.session_name == "Avondsessie"
    # december hoort bij het jaar vóór de finale
    assert first.start == datetime(2025, 12, 11, 19, 0, tzinfo=timezone.utc)
    assert not first.estimated_time and ms[1].estimated_time
    # [[Link|Naam]] en namen zonder link
    names = {m.home for m in ms} | {m.away for m in ms}
    assert "Ryan Searle" in names and "David Davies" in names and "Michael Smith" in names
    final = ms[-1]
    assert final.round_name == "Final" and final.title == "Luke Littler 7–1 Gian van Veen"
    assert final.start == datetime(2026, 1, 3, 20, 0, tzinfo=timezone.utc)


def test_wk_walkover_and_sessions():
    ms = parse_wk_schedule(WK_2026, 2026)
    wo = [m for m in ms if m.walkover][0]
    assert wo.winner == "Jonny Clayton" and wo.status == "finished"
    sessions = build_sessions(2026, ms)
    assert len(sessions) == 7
    jan1 = [s for s in sessions if s.start.date().isoformat() == "2026-01-01"]
    assert [s.name for s in jan1] == ["Middagsessie", "Avondsessie"]
    assert jan1[0].rounds == ["Kwartfinale"]


def test_wk_dates_and_remaining():
    assert wk_target_season(date(2026, 10, 3)) == 2027
    assert wk_target_season(date(2027, 1, 2)) == 2027
    assert wk_target_season(date(2027, 2, 1)) == 2028
    assert wk_period(2027, []) == (date(2026, 12, 11), date(2027, 1, 3))
    ms = parse_wk_schedule(WK_2026, 2026)
    remaining = still_in(ms)
    assert "Luke Littler" in remaining
    assert "Gian van Veen" not in remaining and "Kim Huybrechts" not in remaining


def test_wk_unknown_players_skipped_and_unplayed():
    text = """==Schedule==
{{hidden begin|title=Friday, 11 December}}
|+ '''Evening session (19:00 [[Greenwich Mean Time|GMT]])'''
| 01 || rowspan=4| 1 || [[Luke Littler]] || v || [[Some Qualifier]] ||
| 02 || TBD || v || TBD ||
==Draw==
"""
    ms = parse_wk_schedule(text, 2027)
    assert len(ms) == 1
    assert ms[0].status == "notstarted" and ms[0].winner is None
    assert ms[0].start == datetime(2026, 12, 11, 19, 0, tzinfo=timezone.utc)


WK_2027 = (Path(__file__).parent / "fixtures" / "wikipedia_wk_2027.txt").read_text()


def test_wk_2027_opmaak():
    """Vette wedstrijdnummers, rowspan met aanhalingstekens en lege TBD-cellen met opmaak."""
    ms = parse_wk_schedule(WK_2027, 2027)
    assert [m.id - 3_000_000 - 2027 * 1000 for m in ms] == [1, 2, 3, 4, 21, 22, 23, 24]
    first = ms[0]
    assert (first.home, first.away, first.home_score, first.away_score) == ("Joe Cullen", "Tommy Morris", 3, 1)
    assert first.status == "finished" and first.winner == "Joe Cullen"
    assert first.round_name == "Round 1"
    assert first.start == datetime(2026, 12, 11, 19, 0, tzinfo=timezone.utc)
    assert ms[1].home == "Max Hopp" and ms[1].away == "Greg Ritchie"
    upcoming = ms[4]
    assert upcoming.status == "notstarted" and upcoming.home == "Kim Huybrechts"
    assert upcoming.session_name == "Avondsessie"
    sessions = [s for s in build_sessions(2027, ms) if s.matches]  # sessies met bekende spelers
    assert len(sessions) == 2
    assert sessions[1].rounds == [ms[4].round_nl]
    assert [m.home for m in sessions[1].matches] == ["Kim Huybrechts", "Rob Cross", "Ross Smith", "Michael Smith"]


def test_wk_recent_sessions_newest_first():
    ms = parse_wk_schedule(WK_2026, 2026)
    sessions = build_sessions(2026, ms)
    recent = recent_sessions(sessions)
    assert [s.start.isoformat() for s in recent] == [
        "2026-01-03T20:00:00+00:00",
        "2026-01-02T19:30:00+00:00",
    ]
    assert recent[0].matches[0].title == "Luke Littler 7–1 Gian van Veen"
    # nog niets gespeeld: lege lijst
    for m in ms:
        m.status = "notstarted"
    assert recent_sessions(build_sessions(2026, ms)) == []


# --- Gemiddelden, lopende partij en meldingen --------------------------------
from datetime import timedelta

from pl_darts.events import EVENT_RESULT, EVENT_START, ResultTracker, current_match


def test_averages_wk_and_pl():
    wk = parse_wk_schedule(WK_2026, 2026)
    first = wk[0]
    assert (first.home_avg, first.away_avg) == (86.24, 89.73)
    final = wk[-1]
    assert (final.home_avg, final.away_avg) == (106.02, 99.94)
    walkover = [m for m in wk if m.walkover][0]
    assert walkover.home_avg is None and walkover.away_avg is None
    pl = parse_wikitext(WIKI_2026, 2026)
    pl_final = [m for m in pl if m.night_number == 17 and m.round_name == "Final"][0]
    assert (pl_final.home_avg, pl_final.away_avg) == (111.67, 105.6)
    assert pl_final.as_dict()["gemiddelde_1"] == 111.67
    assert first.as_dict()["competitie"] == "WK"


def _jan1_sessions():
    ms = parse_wk_schedule(WK_2026, 2026)
    for m in ms:  # 1 januari nog niet gespeeld maken
        if m.start.date().isoformat() == "2026-01-01":
            m.status, m.winner, m.home_score, m.away_score = "notstarted", None, None, None
    return ms, build_sessions(2026, ms)


def test_current_match_follows_the_session():
    ms, sessions = _jan1_sessions()
    afternoon = datetime(2026, 1, 1, 12, 30, tzinfo=timezone.utc)
    assert current_match(sessions, afternoon - timedelta(minutes=5)) is None
    m = current_match(sessions, afternoon + timedelta(minutes=10))
    assert (m.home, m.away) == ("Ryan Searle", "Jonny Clayton")
    # eerste partij klaar -> de tweede is bezig
    m.status, m.winner = "finished", "Ryan Searle"
    m2 = current_match(sessions, afternoon + timedelta(minutes=70))
    assert m2.home == "Gary Anderson"
    # lang na de sessie: niets meer bezig, ook al ontbreekt de uitslag
    assert current_match(sessions, afternoon + timedelta(hours=5)) is None


def test_tracker_reports_only_new_things():
    ms, sessions = _jan1_sessions()
    tracker = ResultTracker()
    assert tracker.update(ms, [None]) == []  # eerste keer: niets melden
    afternoon = datetime(2026, 1, 1, 12, 40, tzinfo=timezone.utc)
    live = current_match(sessions, afternoon)
    events = tracker.update(ms, [live])
    assert events == [(EVENT_START, live)]
    assert tracker.update(ms, [live]) == []  # niet dubbel
    live.status, live.winner, live.home_score, live.away_score = "finished", "Ryan Searle", 5, 2
    events = tracker.update(ms, [current_match(sessions, afternoon)])
    kinds = [(k, m.home) for k, m in events]
    assert (EVENT_RESULT, "Ryan Searle") in kinds
    assert (EVENT_START, "Gary Anderson") in kinds


def test_averages_2027_layout():
    text = (Path(__file__).parent / "fixtures" / "wikipedia_wk_2027_snippet.txt").read_text()
    ms = parse_wk_schedule(text, 2027)
    assert [(m.home, m.away, m.home_avg, m.away_avg) for m in ms] == [
        ("Joe Cullen", "Tommy Morris", 96.96, 91.54),
        ("Max Hopp", "Greg Ritchie", 97.73, 93.94),
        ("Luke Littler", "Christian Kist", 102.10, 91.75),
    ]


def test_wk_pdcflag_opmaak():
    """Editie 2026/27: spelers als {{PDCFlag|Naam|avg=..|b=1}} (dec 2026 omgezet op Wikipedia)."""
    text = (Path(__file__).parent / "fixtures" / "wikipedia_wk_2027_pdcflag.txt").read_text(encoding="utf-8")
    ms = parse_wk_schedule(text, 2027)
    assert [(m.home, m.away) for m in ms] == [
        ("Joe Cullen", "Tommy Morris"),
        ("Luke Littler", "Christian Kist"),
        ("Kim Huybrechts", "Haruki Muramatsu"),
        ("Ross Smith", "Rusty-Jake Rodriguez"),
        ("Alan Soutar", "Alexander Merkx"),
        ("Gian van Veen", "Gary Anderson"),
    ]
    assert ms[0].status == "finished" and ms[0].winner == "Joe Cullen"
    assert (ms[0].home_avg, ms[0].away_avg) == (96.96, 91.54)
    assert ms[2].winner == "Haruki Muramatsu" and ms[2].home_avg == 86.93
    assert ms[3].away_avg == 90.57
    assert ms[5].status == "notstarted" and ms[5].round_name == "Round 3"
    recent = recent_sessions(build_sessions(2027, ms))
    assert recent[0].matches[0].home == "Alan Soutar"


def test_spoilervrij_verbergt_uitslag():
    from pl_darts.model import set_spoilervrij
    text = (Path(__file__).parent / "fixtures" / "wikipedia_wk_2027_pdcflag.txt").read_text(encoding="utf-8")
    ms = parse_wk_schedule(text, 2027)
    done, todo = ms[0], ms[5]
    try:
        set_spoilervrij(True)
        assert done.title == "Joe Cullen – Tommy Morris"
        d = done.as_dict()
        assert d["stand"] is None and d["winnaar"] is None and d["gemiddelde_1"] is None
        assert d["uitslag_verborgen"] is True and d["speler_1"] == "Joe Cullen"
        assert todo.as_dict()["uitslag_verborgen"] is False
    finally:
        set_spoilervrij(False)
    assert done.title == "Joe Cullen 3–1 Tommy Morris"
    assert done.as_dict()["winnaar"] == "Joe Cullen"


def test_wk_sessie_met_onbekende_spelers():
    """De sessie van bijv. de kwartfinales bestaat al voordat de spelers bekend zijn."""
    text = (Path(__file__).parent / "fixtures" / "wikipedia_wk_2027_pdcflag.txt").read_text(encoding="utf-8")
    ms = parse_wk_schedule(text, 2027)
    assert all(m.home and m.away for m in ms)
    sessions = build_sessions(2027, ms)
    last = sessions[-1]
    assert last.start == datetime(2027, 1, 1, 19, 0, tzinfo=timezone.utc)
    assert last.matches == [] and last.rounds == ["Kwartfinale"]
    assert last.name == "Avondsessie"


def test_wk_schema_volgorde():
    """Schema per ronde; volgorde afgeleid van de spelers in de ronde erna."""
    from pl_darts.model import Match
    from pl_darts.wk import WkMatches, wk_schema

    def m(nr, rnd, a, b, hs=None, as_=None):
        x = Match(id=3_000_000 + 2027 * 1000 + nr, season=2027,
                  start=datetime(2026, 12, 11, 19, tzinfo=timezone.utc), home=a, away=b,
                  home_score=hs, away_score=as_, status="finished" if hs is not None else "notstarted",
                  round_name=rnd, best_of_legs=None, night_number=None,
                  winner=(a if (hs or 0) > (as_ or 0) else b) if hs is not None else None)
        return x

    ms = WkMatches([
        m(1, "Round 1", "A", "B", 3, 0), m(2, "Round 1", "C", "D", 0, 3),
        m(3, "Round 1", "E", "F", 3, 1), m(4, "Round 1", "G", "H", 1, 3),
        m(9, "Round 2", "H", "E", 4, 2),   # eerst gespeeld, maar hoort bij de onderste helft
        m(10, "Round 2", "A", "D"),
    ])
    ms.open_slots = [(datetime(2027, 1, 3, 20, tzinfo=timezone.utc), "Avondsessie", "Finale", 127)]
    rondes = wk_schema(ms)
    assert [r["ronde"] for r in rondes] == ["Ronde 1", "Ronde 2", "Finale"]
    r1 = [p["nr"] for p in rondes[0]["partijen"]]
    r2 = [p["nr"] for p in rondes[1]["partijen"]]
    assert r2 == [9, 10]                 # laatste ronde met spelers: op nummer
    assert r1 == [4, 3, 1, 2]            # H (4) en E (3) eerst, dan A (1) en D (2)
    assert rondes[2]["partijen"][0]["speler_1"] is None
    assert rondes[0]["partijen"][2]["winnaar"] == "A" and rondes[0]["partijen"][2]["stand"] == "3–0"
