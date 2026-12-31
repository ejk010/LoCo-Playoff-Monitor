from collections import defaultdict
from functools import cmp_to_key
import json
import os
import re
from bs4 import BeautifulSoup
import requests

# --- Configuration ---
LGID = "691"
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
STATE_FILE = "playoff_status.json"
SNAPSHOT_FILE = "playoff_snapshot.json"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36"
    )
}

# Reused directly from your Draft Monitor check.py
TEAM_ROLE_MAP = {
    "Diamondbacks": "<@&773898276940152833>",
    "Braves": "<@&622615242978885632>",
    "Orioles": "<@&728717530096468149>",
    "Red Sox": "<@&1180931211858809023>",
    "Cubs": "<@&773897833211625473>",
    "White Sox": "<@&622615457299693578>",
    "Reds": "<@&773898419143442432>",
    "Indians": "<@&773898193041358879>",
    "Rockies": "<@&773898540321079316>",
    "Tigers": "<@&622615931625144341>",
    "Astros": "<@&962525228636987402>",
    "Royals": "<@&622614419486015510>",
    "Angels": "<@&622613488824483840>",
    "Dodgers": "<@&962525782977150996>",
    "Marlins": "<@&752626736125968474>",
    "Brewers": "<@&622613398701604865>",
    "Twins": "<@&728718027645780018>",
    "Mets": "<@&622613734896041994>",
    "Yankees": "<@&622952290428387329>",
    "Athletics": "<@&773897507272261683>",
    "Phillies": "<@&622614284979011595>",
    "Pirates": "<@&622615936234684416>",
    "Cardinals": "<@&622613261841596426>",
    "Padres": "<@&622618093868548097>",
    "Giants": "<@&622615034157203469>",
    "Mariners": "<@&622612991413714975>",
    "Rays": "<@&623340295517634560>",
    "Rangers": "<@&622613054642978817>",
    "Blue Jays": "<@&622615298322989070>",
    "Nationals": "<@&1180930959642722404>",
}

TEAMS = {
    # American League
    "Baltimore Orioles": {"short": "Orioles", "tid": "2296bc45-e4fc-421e-a359-89bbbbe8d707", "league": "AL", "division": "AL East"},
    "Boston Red Sox": {"short": "Red Sox", "tid": "0036e9fc-3728-438f-a69c-ea53e9f12d8c", "league": "AL", "division": "AL East"},
    "New York Yankees": {"short": "Yankees", "tid": "6cd2b196-4468-4fa8-b70e-f56e641fa689", "league": "AL", "division": "AL East"},
    "Toronto Blue Jays": {"short": "Blue Jays", "tid": "4c21a0de-f287-4561-95cd-91f1bac388ee", "league": "AL", "division": "AL East"},
    "Tampa Bay Rays": {"short": "Rays", "tid": "a9470d70-1eef-432a-bd6f-60ab9edabdd6", "league": "AL", "division": "AL East"},

    "Chicago White Sox": {"short": "White Sox", "tid": "47128e91-e8f3-4732-aa8e-70461e28aa29", "league": "AL", "division": "AL Central"},
    "Cleveland Indians": {"short": "Indians", "tid": "a84f0b12-674a-4450-8978-a6a5bccb262b", "league": "AL", "division": "AL Central"},
    "Kansas City Royals": {"short": "Royals", "tid": "38eb0d72-b98b-4162-af7b-87c7389c2e36", "league": "AL", "division": "AL Central"},
    "Detroit Tigers": {"short": "Tigers", "tid": "c945da85-cbc2-460d-ad97-07db5fb9299f", "league": "AL", "division": "AL Central"},
    "Minnesota Twins": {"short": "Twins", "tid": "60d9343c-bc1c-416a-ae52-440a8df1c11e", "league": "AL", "division": "AL Central"},

    "Oakland Athletics": {"short": "Athletics", "tid": "17293e37-ac80-498f-9143-13c0be097188", "league": "AL", "division": "AL West"},
    "Houston Astros": {"short": "Astros", "tid": "94363a19-7323-40c6-a0c6-61a3de0391b7", "league": "AL", "division": "AL West"},
    "Seattle Mariners": {"short": "Mariners", "tid": "0acc3c3e-8c35-4627-bb1e-f8009a9ed2f4", "league": "AL", "division": "AL West"},
    "Texas Rangers": {"short": "Rangers", "tid": "9dd9d229-5041-451a-af99-5ef38da29ca3", "league": "AL", "division": "AL West"},
    "Los Angeles Angels": {"short": "Angels", "tid": "73bbbac3-995b-45e5-910c-dc43d11502fc", "league": "AL", "division": "AL West"},

    # National League
    "Miami Marlins": {"short": "Marlins", "tid": "a46f7c79-ecb2-41c7-8450-a05471f66130", "league": "NL", "division": "NL East"},
    "Philadelphia Phillies": {"short": "Phillies", "tid": "63a19ea7-ce90-445c-8bb9-e37e03d52945", "league": "NL", "division": "NL East"},
    "Atlanta Braves": {"short": "Braves", "tid": "68745160-6d81-433b-ba48-cbd0d22723db", "league": "NL", "division": "NL East"},
    "New York Mets": {"short": "Mets", "tid": "97f25c0f-9d73-431d-84aa-3dc07b6c8a7b", "league": "NL", "division": "NL East"},
    "Washington Nationals": {"short": "Nationals", "tid": "2b7a5e1f-fa2c-468f-bed6-8b75e87a1be2", "league": "NL", "division": "NL East"},

    "Chicago Cubs": {"short": "Cubs", "tid": "152e2bce-b3da-4006-9c13-2c8c9ec1fda8", "league": "NL", "division": "NL Central"},
    "Milwaukee Brewers": {"short": "Brewers", "tid": "91064ce1-74b9-4d05-ba74-211a5017e23c", "league": "NL", "division": "NL Central"},
    "Pittsburgh Pirates": {"short": "Pirates", "tid": "3800cd39-409f-482a-aef8-0f987cae8e97", "league": "NL", "division": "NL Central"},
    "St. Louis Cardinals": {"short": "Cardinals", "tid": "c3ad0a98-91dd-4027-8cec-5e4ed7654959", "league": "NL", "division": "NL Central"},
    "Cincinnati Reds": {"short": "Reds", "tid": "375dd9ff-6b16-4270-910e-2d999bc40ff6", "league": "NL", "division": "NL Central"},

    "San Diego Padres": {"short": "Padres", "tid": "e0f50b7a-029e-437a-9802-52da971456c6", "league": "NL", "division": "NL West"},
    "Los Angeles Dodgers": {"short": "Dodgers", "tid": "e66d15a7-1964-409b-b1e9-342e2881bc94", "league": "NL", "division": "NL West"},
    "Arizona Diamondbacks": {"short": "Diamondbacks", "tid": "ba24ce80-12c4-4153-b7c2-7ffd2df2315e", "league": "NL", "division": "NL West"},
    "Colorado Rockies": {"short": "Rockies", "tid": "2ace879e-87fb-484c-ad8f-3fb7593b1ebf", "league": "NL", "division": "NL West"},
    "San Francisco Giants": {"short": "Giants", "tid": "5d0c0bbb-fe32-4d32-860f-563464d7b4f8", "league": "NL", "division": "NL West"},
}

SHORT_TO_FULL = {meta["short"]: full for full, meta in TEAMS.items()}


def fetch_soup(url):
  r = requests.get(url, headers=HEADERS, timeout=15)
  r.raise_for_status()
  return BeautifulSoup(r.text, "html.parser")


def fetch_advanced_standings(tid, own_league, own_div_short):
  url = f"https://www.pennantchase.com/socialREST/AdvancedStandings.aspx?boot=y&lgid={LGID}&tid={tid}"
  soup = fetch_soup(url)
  res = {"record": (0, 0), "div_rec": (0, 0), "lg_rec": (0, 0), "h2h": {}}
  section = None

  for tr in soup.find_all("tr"):
    cols = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
    if len(cols) < 2:
      continue
    label = cols[0].rstrip(":").strip()
    m = re.search(r"(\d+)\s*-\s*(\d+)", " ".join(cols[1:]))
    if not m:
      continue
    w, l = int(m.group(1)), int(m.group(2))

    if label == "Record":
      res["record"] = (w, l)
    elif label.startswith("American Lea"):
      section = "AL"
      if own_league == "AL":
        res["lg_rec"] = (w, l)
    elif label.startswith("National Lea"):
      section = "NL"
      if own_league == "NL":
        res["lg_rec"] = (w, l)
    elif label in ("East", "Central", "West"):
      if section == own_league and label == own_div_short:
        res["div_rec"] = (w, l)
    elif label in SHORT_TO_FULL:
      res["h2h"][SHORT_TO_FULL[label]] = (w, l)
  return res


def fetch_power_rankings():
  url = f"https://www.pennantchase.com/league/baseball/powerranking?lgid={LGID}"
  soup = fetch_soup(url)
  ranks = {}
  rank = 1
  for tr in soup.find_all("tr"):
    text = tr.get_text(" ", strip=True)
    for team in TEAMS:
      if team in text and team not in ranks:
        ranks[team] = rank
        rank += 1
        break
  return ranks


def win_pct(w, l):
  return w / (w + l) if (w + l) > 0 else 0.0


def wins_tiebreaker(a, b, data, ranks):
  """4-step order: H2H -> Intradivision -> Intraleague -> Power Rankings."""
  h2h_a = data[a]["h2h"].get(b, (0, 0))
  h2h_b = (h2h_a[1], h2h_a[0])
  if win_pct(*h2h_a) != win_pct(*h2h_b):
    return win_pct(*h2h_a) > win_pct(*h2h_b)
  if win_pct(*data[a]["div_rec"]) != win_pct(*data[b]["div_rec"]):
    return win_pct(*data[a]["div_rec"]) > win_pct(*data[b]["div_rec"])
  if win_pct(*data[a]["lg_rec"]) != win_pct(*data[b]["lg_rec"]):
    return win_pct(*data[a]["lg_rec"]) > win_pct(*data[b]["lg_rec"])
  return ranks.get(a, 99) < ranks.get(b, 99)


def rank_teams(team_list, data, ranks):
  def cmp(a, b):
    pa, pb = win_pct(data[a]["w"], data[a]["l"]), win_pct(
        data[b]["w"], data[b]["l"]
    )
    if pa != pb:
      return -1 if pa > pb else 1
    return -1 if wins_tiebreaker(a, b, data, ranks) else 1

  return sorted(team_list, key=cmp_to_key(cmp))


def load_state():
  default_entry = {
      "playoffs": False,
      "division": False,
      "bye": False,
      "locked_seed": None,
      "eliminated": False,
  }
  if os.path.exists(STATE_FILE):
    with open(STATE_FILE, "r") as f:
      loaded = json.load(f)
    # Ensure any older state file picks up new keys like "bye" and "locked_seed"
    for t in TEAMS:
      loaded.setdefault(t, dict(default_entry))
      for k, v in default_entry.items():
        loaded[t].setdefault(k, v)
    return loaded
  return {t: dict(default_entry) for t in TEAMS}


def save_state(state):
  with open(STATE_FILE, "w") as f:
    json.dump(state, f, indent=2)


def send_discord(content):
  if not WEBHOOK_URL or not content:
    return
  requests.post(WEBHOOK_URL, json={"content": content}, timeout=15)


def mention(team):
  short = TEAMS[team]["short"]
  return TEAM_ROLE_MAP.get(short, f"**{team}**")


def main():
  if not WEBHOOK_URL:
    print("Error: DISCORD_WEBHOOK_URL not set.")
    return

  state = load_state()
  ranks = fetch_power_rankings()
  data = {}

  for team, meta in TEAMS.items():
    div_short = meta["division"].split()[1]
    adv = fetch_advanced_standings(meta["tid"], meta["league"], div_short)
    w, l = adv["record"]
    data[team] = {
        "w": w,
        "l": l,
        "left": max(0, 162 - (w + l)),
        "div_rec": adv["div_rec"],
        "lg_rec": adv["lg_rec"],
        "h2h": adv["h2h"],
    }

  announcements = []
  picture_lines = ["**Current LoCo Playoff Picture**"]

  for lg in ["AL", "NL"]:
    lg_teams = [t for t, m in TEAMS.items() if m["league"] == lg]
    divs = defaultdict(list)
    for t in lg_teams:
      divs[TEAMS[t]["division"]].append(t)

    # Evaluate clinches & eliminations (each milestone announces independently)
    for t in lg_teams:
      t_w, t_l, t_max = (
          data[t]["w"],
          data[t]["l"],
          data[t]["w"] + data[t]["left"],
      )
      rivals = [r for r in divs[TEAMS[t]["division"]] if r != t]

      div_clinched = all(
          (data[r]["w"] + data[r]["left"] < t_w)
          or (
              data[r]["w"] + data[r]["left"] == t_w
              and wins_tiebreaker(t, r, data, ranks)
          )
          for r in rivals
      )
      can_pass_in_lg = sum(
          1
          for o in lg_teams
          if o != t
          and (
              data[o]["w"] + data[o]["left"] > t_w
              or (
                  data[o]["w"] + data[o]["left"] == t_w
                  and not wins_tiebreaker(t, o, data, ranks)
              )
          )
      )

      playoffs = div_clinched or (can_pass_in_lg < 6)
      bye_clinched = div_clinched and (can_pass_in_lg <= 1)

      already_ahead = sum(
          1
          for o in lg_teams
          if o != t
          and (
              data[o]["w"] > t_max
              or (
                  data[o]["w"] == t_max
                  and not wins_tiebreaker(t, o, data, ranks)
              )
          )
      )
      eliminated = already_ahead >= 6

      if playoffs and not state[t]["playoffs"]:
        state[t]["playoffs"] = True
        announcements.append(
            f"✅ The {mention(t)} have clinched a **postseason berth**!"
            f" ({t_w}-{t_l})"
        )

      if div_clinched and not state[t]["division"]:
        state[t]["division"] = True
        announcements.append(
            f"🏆 The {mention(t)} have clinched the **{TEAMS[t]['division']}**!"
            f" ({t_w}-{t_l})"
        )

      if bye_clinched and not state[t]["bye"]:
        state[t]["bye"] = True
        announcements.append(
            f"🎉🎉 The {mention(t)} have clinched a **First Round Bye** in the {lg}!"
            f" ({t_w}-{t_l})"
        )

      if eliminated and not state[t]["eliminated"]:
        state[t]["eliminated"] = True
        announcements.append(
            f"❌ The {mention(t)} have been **eliminated** from postseason"
            f" contention. ({t_w}-{t_l})"
        )

    # Build Playoff Picture (3 Div Winners + 3 Wild Cards)
    div_winners = [rank_teams(divs[d], data, ranks)[0] for d in sorted(divs)]
    div_winners = rank_teams(div_winners, data, ranks)
    wc_pool = [t for t in lg_teams if t not in div_winners]
    wild_cards = rank_teams(wc_pool, data, ranks)[:3]

    picture_lines.append(f"\n**__{lg}__**")
    for i, t in enumerate(div_winners + wild_cards, start=1):
      label = TEAMS[t]["division"] if i <= 3 else f"WC{i - 3}"
      t_w, t_l, t_max = (
          data[t]["w"],
          data[t]["l"],
          data[t]["w"] + data[t]["left"],
      )

      # Check if this team is mathematically locked into its exact seed (1-6)
      if state[t]["playoffs"] and state[t].get("locked_seed") is None:
        pool = div_winners if i <= 3 else lg_teams
        guaranteed_ahead = sum(
            1
            for o in pool
            if o != t
            and (
                data[o]["w"] > t_max
                or (
                    data[o]["w"] == t_max
                    and not wins_tiebreaker(t, o, data, ranks)
                )
            )
        )
        can_pass = sum(
            1
            for o in pool
            if o != t
            and (
                data[o]["w"] + data[o]["left"] > t_w
                or (
                    data[o]["w"] + data[o]["left"] == t_w
                    and not wins_tiebreaker(t, o, data, ranks)
                )
            )
        )
        if guaranteed_ahead == can_pass == (i - 1):
          state[t]["locked_seed"] = i
          seed_name = (
              f"the **#{i} seed** ({label})" if i <= 3 else f"**{label}**"
          )
          announcements.append(
              f"🔒 The {mention(t)} are officially locked into {seed_name} in"
              f" the {lg}! ({t_w}-{t_l})"
          )

      badges = ""
      if state[t]["division"]:
        badges += "y"
      if state[t]["bye"]:
        badges += "b"
      if not badges and state[t]["playoffs"]:
        badges = "x"
      badge = f" `{badges}`" if badges else ""
      lock_icon = " 🔒" if state[t].get("locked_seed") == i else ""
      picture_lines.append(
          f"**{i}.** {t} ({data[t]['w']}-{data[t]['l']}) *{label}*{badge}{lock_icon}"
      )

  picture_lines.append(
      "\n*Key: `x` = Clinched Postseason | `y` = Clinched Division | `b` ="
      " First Round Bye | 🔒 = Locked into Seed*"
  )

  save_state(state)

  # Save snapshot for the /playoff-picture Discord bot
  with open(SNAPSHOT_FILE, "w") as f:
    json.dump({"picture": "\n".join(picture_lines)}, f, indent=2)

  # ONLY post clinch/elimination alerts automatically
  for msg in announcements:
    send_discord(msg)


if __name__ == "__main__":
  main()
