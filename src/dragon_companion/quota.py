"""Track the two independent local usage windows without inventing a refill."""
from datetime import datetime

KEYS = ("primary", "secondary")
EMPTY_POSES = frozenset(("drool", "drool_turn", "drool_reverse", "drool_back", "wipe", "bowl", "dry_feed", "empty_pat", "flop"))


def expires(part, stamp):
    if part.get("resets_at", 0) > 0:
        return part["resets_at"]
    if stamp > 0 and 0 < part.get("window_minutes", 0) <= 60 * 24 * 365:
        return stamp + 60 * part["window_minutes"]
    return 0


class Quota:
    def __init__(self):
        self.limits = {}
        self.stamps = {}
        self.expired = set()
        self.pending = set()
        self.empty = ()

    def update(self, wall, snapshot=None):
        """A time boundary invalidates a gauge. Only fresh usage confirms recovery."""
        old = self.empty
        waiting = bool(self.pending)
        if snapshot and not snapshot.error:
            stamp = snapshot.rate_at
            for key in KEYS:
                entry = (snapshot.rate_limits or {}).get(key)
                if not entry or "used_percent" not in entry:
                    continue
                if stamp < self.stamps.get(key, 0):
                    continue
                self.limits[key] = entry
                self.stamps[key] = stamp
        self.expired.clear()
        empty = []
        for key, entry in self.limits.items():
            deadline = expires(entry, self.stamps[key])
            if deadline and wall >= deadline:
                self.expired.add(key)
            elif entry["used_percent"] >= 100:
                empty.append(key)
                self.pending.add(key)
            else:
                self.pending.discard(key)
        self.empty = tuple(sorted(empty))
        if self.empty and not old:
            return "empty"
        if waiting and not self.pending:
            return "refill"
        if old and not self.empty:
            return "expired"
        return ""

    def line_key(self):
        if len(self.empty) > 1:
            return "dry_both"
        if self.empty:
            first = self.limits[self.empty[0]]
            if first.get("window_minutes") == 10080:
                return "dry_week"
            if first.get("window_minutes") == 300:
                return "dry_short"
        return "drool"

    def report(self, wall):
        if not self.empty:
            return "新记录还没到。等小泡再去看一眼。" if self.pending else "还有额度！纸巾暂时用不上啦。"
        deadlines = [self.limits[k].get("resets_at", 0) for k in self.empty]
        if not all(deadlines):
            return "额度见底啦，还没收到重置时间。"
        try:
            target = max(deadlines)
            fmt = "%H:%M" if datetime.fromtimestamp(wall).date() == datetime.fromtimestamp(target).date() else "%m/%d %H:%M"
            when = datetime.fromtimestamp(target).strftime(fmt)
        except (ValueError, OverflowError, OSError):
            return "重置时间没看清。小泡，把钟擦擦。"
        if len(deadlines) > 1:
            return f"两格都空了。较晚那格预计 {when} 重置。"
        label = "周额度" if self.line_key() == "dry_week" else "这格额度"
        return f"{label}预计 {when} 重置。我先把口水收好。"
