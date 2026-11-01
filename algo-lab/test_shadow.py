"""The shadow's two pieces of logic that can silently lie: the K3 stop streak and the never-pool-points rule.
    python test_shadow.py"""
import shadow


def row(why, R, idx="NIFTY", setup="A"):
    return {"setup": setup, "idx": idx, "exit_why": why, "R": R, "prem_pts": R * 10, "side": "SELL", "dte": 1,
            "rs": R * 100, "lots": 5}


def k3(rows):
    return next(k for k in shadow.kill_rules({"demo_sell": rows, "demo_buy": [], "v2": []}) if k["id"] == "K3")


# three STOPs in a row trigger and stay triggered after a win; a broken run does not
hit = k3([row("STOP", -1), row("STOP", -0.9), row("STOP", -1.2), row("TIME 15:00", 2)])
assert hit["hit"] and hit["n"] == 0, hit
assert not k3([row("STOP", -1), row("TIME 15:00", 1), row("STOP", -1)])["hit"]
assert not k3([row("STOP", -0.5), row("STOP", -0.5), row("STOP", -0.5)])["hit"]      # stops above -0.8R don't count

# premium points are summed per index, never across them
cs = shadow.cells({"demo_sell": [row("TIME", 1), row("TIME", 2, idx="SENSEX")]})
assert [c["pts"] for c in cs] == [10.0, 20.0, None] and cs[-1]["n"] == 2 and cs[-1]["R"] == 3
print("test_shadow ok")
