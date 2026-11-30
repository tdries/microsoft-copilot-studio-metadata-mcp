"""The decoded inventory: every agent with its parts and dependencies, plus the analyses on top.

``Inventory.load`` reads the agent tables once, decodes them and keeps the result in memory.
Everything the semantic tools answer (profiles, dependency search, health rules, comparisons,
snapshot diffs) is computed here, so it behaves the same in live and snapshot mode.
"""

from __future__ import annotations

import difflib
import hashlib
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from . import decode
from .client import Row, Source, SourceError
from .model import TABLES, label

BOT_COLUMNS = [
    "botid",
    "name",
    "schemaname",
    "authenticationmode",
    "authenticationtrigger",
    "accesscontrolpolicy",
    "authorizedsecuritygroupids",
    "configuration",
    "applicationmanifestinformation",
    "synchronizationstatus",
    "publishedon",
    "createdon",
    "modifiedon",
    "language",
    "template",
    "statecode",
    "statuscode",
    "ismanaged",
    "_ownerid_value",
    "_createdby_value",
    "_modifiedby_value",
    "_publishedby_value",
]
COMPONENT_COLUMNS = [
    "botcomponentid",
    "name",
    "schemaname",
    "componenttype",
    "data",
    "description",
    "createdon",
    "modifiedon",
    "_parentbotid_value",
    "_parentbotcomponentid_value",
    "_parentbotcomponentcollectionid_value",
    "_ownerid_value",
]
LINK_TABLES = [name for name, spec in TABLES.items() if spec["ring"] == "link"]
REF_NAME = {  # ref table -> column that names a row
    "connectionreference": "connectionreferencedisplayname",
    "workflow": "name",
    "dvtablesearch": "name",
    "environmentvariabledefinition": "schemaname",
    "aipluginoperation": "name",
    "msdyn_aimodel": "msdyn_name",
    "botcomponentcollection": "name",
    "botcontentpack": "name",
}
REF_EXTRA = {"connectionreference": ["connectionreferencelogicalname", "connectorid"], "workflow": ["category", "statecode"]}
REF_FILTER = {"workflow": "category eq 5"}  # cloud flows only; never classic workflows or their definitions
_DEFAULT_NAME = re.compile(r"^(agent|copilot|bot|untitled( agent)?|new agent)\s*\d*$", re.IGNORECASE)
_WS = re.compile(r"\s+")


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def digest(text: Any) -> str:
    return hashlib.sha256(str(text or "").encode()).hexdigest()[:12]


@dataclass
class Component:
    id: str
    name: str
    schemaname: str
    type_code: int | None
    type: str
    description: str | None
    modified: str | None
    created: str | None
    decoded: dict[str, Any]
    data_hash: str
    data_chars: int

    @property
    def role(self) -> str:
        return str(self.decoded.get("is") or "unknown")

    def brief(self) -> dict[str, Any]:
        out: dict[str, Any] = {"id": self.id, "name": self.name, "is": self.role}
        d = self.decoded
        if self.role == "topic":
            out.update(trigger=d.get("trigger"), origin=d.get("origin"), steps=d.get("step_count"))
        elif self.role == "action":
            out.update(
                calls=d.get("calls"),
                connector=d.get("connector"),
                operation=d.get("operation"),
                credential_mode=d.get("credential_mode"),
            )
        elif self.role == "knowledge source":
            out.update(source_type=d.get("source_type"), site=d.get("site"), credential_mode=d.get("credential_mode"))
        elif self.role == "instructions":
            out.update(instruction_chars=d.get("instruction_chars"))
        elif self.role in ("unknown", "unparseable"):
            out.update(yaml_kind=d.get("kind"), decoded=False)
        return {k: v for k, v in out.items() if v is not None}


@dataclass
class Agent:
    id: str
    name: str
    schemaname: str
    row: Row
    settings: dict[str, Any]
    components: list[Component] = field(default_factory=list)
    uses: list[dict[str, Any]] = field(default_factory=list)  # dependency index: kind, value, via

    def by_role(self, role: str) -> list[Component]:
        return [c for c in self.components if c.role == role]

    @property
    def instructions(self) -> str:
        return "\n\n".join(str(c.decoded.get("instructions") or "") for c in self.by_role("instructions")).strip()

    @property
    def published(self) -> bool:
        return bool(self.row.get("publishedon"))

    def owner(self) -> str | None:
        return self.row.get("_ownerid_value_label") or self.row.get("_ownerid_value")

    def summary(self) -> dict[str, Any]:
        topics = self.by_role("topic")
        s = self.settings
        instr = self.by_role("instructions")
        return {
            "id": self.id,
            "name": self.name,
            "schema_name": self.schemaname,
            "owner": self.owner(),
            "created": self.row.get("createdon"),
            "modified": self.row.get("modifiedon"),
            "published": self.row.get("publishedon"),
            "authentication": label("bot.authenticationmode", self.row.get("authenticationmode")),
            "access": label("bot.accesscontrolpolicy", self.row.get("accesscontrolpolicy")),
            "state": label("bot.statecode", self.row.get("statecode")),
            "status": label("bot.statuscode", self.row.get("statuscode")),
            "orchestration": "generative" if s.get("generative_orchestration") else "classic",
            "model_knowledge": s.get("model_knowledge"),
            "web_browsing": bool(s.get("web_search") or any(c.decoded.get("web_browsing") for c in instr)),
            "channels": s.get("channels") or [],
            "topic_count": len(topics),
            "custom_topic_count": sum(1 for t in topics if t.decoded.get("origin") == "custom"),
            "action_count": len(self.by_role("action")),
            "knowledge_source_count": len(self.by_role("knowledge source")),
            "file_count": len(self.by_role("file")),
            "instruction_chars": len(self.instructions),
            "connectors": sorted({u["value"] for u in self.uses if u["kind"] == "connector"}),
        }

    def profile(self, detail: str = "summary") -> dict[str, Any]:
        out = self.summary()
        out["settings"] = {
            **{k: v for k, v in self.settings.items() if v not in (None, [], "")},
            "authentication_trigger": label("bot.authenticationtrigger", self.row.get("authenticationtrigger")),
            "authorized_group_ids": self.row.get("authorizedsecuritygroupids") or None,
            "language_lcid": self.row.get("language"),
            "template": self.row.get("template"),
            "managed": self.row.get("ismanaged"),
        }
        instr = self.by_role("instructions")
        out["instructions"] = self.instructions
        out["conversation_starters"] = [s for c in instr for s in c.decoded.get("conversation_starters", [])]
        out["actions"] = [c.brief() for c in self.by_role("action")]
        out["knowledge"] = [c.brief() for c in self.by_role("knowledge source")] + [c.brief() for c in self.by_role("file")]
        topics = self.by_role("topic")
        if detail == "full":
            out["topics"] = [c.brief() for c in topics]
        else:
            out["topics_by_origin"] = dict(Counter(str(t.decoded.get("origin")) for t in topics))
            out["custom_topic_names"] = [t.name for t in topics if t.decoded.get("origin") == "custom"][:40]
        other = [
            c.brief() for c in self.components if c.role not in ("topic", "action", "knowledge source", "file", "instructions")
        ]
        if other:
            out["other_components"] = other
        out["dependencies"] = _group_uses(self.uses)
        return out


def _group_uses(uses: list[dict[str, Any]]) -> dict[str, list[str]]:
    grouped: dict[str, set[str]] = defaultdict(set)
    for u in uses:
        grouped[u["kind"]].add(str(u["value"]))
    return {k: sorted(v) for k, v in sorted(grouped.items())}


class Inventory:
    def __init__(self) -> None:
        self.agents: dict[str, Agent] = {}
        self.components: dict[str, Component] = {}
        self.component_agent: dict[str, str] = {}
        self.raw: dict[str, list[Row]] = {}
        self.warnings: list[str] = []
        self.unattached: list[str] = []  # components that belong to no visible agent
        self.unreadable: set[str] = set()  # tables this identity could not read
        self.unresolved: dict[str, list[tuple[str, str]]] = defaultdict(list)  # component -> links to rows we cannot read
        self.now: datetime = datetime.now(timezone.utc)
        self.source_info: dict[str, Any] = {}

    # ------------------------------------------------------------ loading
    @classmethod
    def load(cls, source: Source) -> Inventory:
        inv = cls()
        inv.source_info = {"mode": source.mode}
        exported = getattr(source, "exported_at", None)
        if parse_time(exported):
            inv.now = parse_time(exported) or inv.now
            inv.source_info["as_of"] = exported
        bots = source.fetch("bot", select=BOT_COLUMNS if source.mode == "live" else None)
        comps = source.fetch("botcomponent", select=COMPONENT_COLUMNS if source.mode == "live" else None)
        inv.raw = {"bot": bots, "botcomponent": comps}
        for table in LINK_TABLES + list(REF_NAME):
            select = None
            if table in REF_NAME and source.mode == "live":  # names only, never the rest of the row
                select = [TABLES[table]["key"], REF_NAME[table]] + REF_EXTRA.get(table, [])
            try:
                if table in LINK_TABLES:
                    inv.raw[table] = source.fetch_links(table)
                else:
                    inv.raw[table] = source.fetch(table, select=select, filter=REF_FILTER.get(table) if select else None)
            except SourceError as exc:
                inv.raw[table] = []
                inv.unreadable.add(table)
                if exc.status not in (404,) or source.mode == "live":
                    inv.warnings.append(f"{table}: not readable ({exc.status or 'error'})")
        inv._build()
        return inv

    def _ref_names(self, table: str) -> dict[str, str]:
        key, name_col = str(TABLES.get(table, {}).get("key") or ""), REF_NAME.get(table, "name")
        return {str(r[key]): str(r.get(name_col) or r[key]) for r in self.raw.get(table, []) if key and r.get(key)}

    def _build(self) -> None:
        for row in self.raw["bot"]:
            agent = Agent(
                id=str(row.get("botid")),
                name=str(row.get("name") or ""),
                schemaname=str(row.get("schemaname") or ""),
                row=row,
                settings=decode.decode_bot_settings(row),
            )
            self.agents[agent.id] = agent
        extra_parent: dict[str, list[str]] = defaultdict(list)
        for link in self.raw.get("bot_botcomponent", []):
            if link.get("botcomponentid") and link.get("botid"):
                extra_parent[str(link["botcomponentid"])].append(str(link["botid"]))
        by_schema = sorted(self.agents.values(), key=lambda a: -len(a.schemaname))
        for row in self.raw["botcomponent"]:
            code = row.get("componenttype")
            comp = Component(
                id=str(row.get("botcomponentid")),
                name=str(row.get("name") or ""),
                schemaname=str(row.get("schemaname") or ""),
                type_code=code if isinstance(code, int) else None,
                type=label("botcomponent.componenttype", code) or f"type {code}",
                description=row.get("description"),
                modified=row.get("modifiedon"),
                created=row.get("createdon"),
                decoded=decode.decode_component(row),
                data_hash=digest(row.get("data")),
                data_chars=len(row.get("data") or ""),
            )
            self.components[comp.id] = comp
            parents = [str(row["_parentbotid_value"])] if row.get("_parentbotid_value") else []
            parents += extra_parent.get(comp.id, [])
            if not parents:  # fall back on the naming rule
                parents = [a.id for a in by_schema if a.schemaname and comp.schemaname.startswith(a.schemaname + ".")][:1]
            for pid in dict.fromkeys(parents):
                if pid in self.agents:
                    self.agents[pid].components.append(comp)
                    self.component_agent.setdefault(comp.id, pid)
            if comp.id not in self.component_agent:
                self.unattached.append(comp.id)
            if comp.role in ("unknown", "unparseable"):
                self.warnings.append(f"component '{comp.name}': YAML kind '{comp.decoded.get('kind')}' is not decoded")
        self._index_uses()

    def _index_uses(self) -> None:
        flows = self._ref_names("workflow")
        links_by_component: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for table in LINK_TABLES:
            a, b = TABLES[table]["links"]
            if a != "botcomponent" or b == "botcomponent":
                continue
            names = self._ref_names(b)
            kind = {
                "workflow": "flow",
                "connectionreference": "connection_reference",
                "dvtablesearch": "dataverse_search",
                "environmentvariabledefinition": "environment_variable",
                "aipluginoperation": "ai_plugin_operation",
                "msdyn_aimodel": "ai_model",
            }[b]
            other_key = TABLES[b]["key"]
            checkable = b not in self.unreadable and bool(names)
            for link in self.raw.get(table, []):
                cid, oid = link.get("botcomponentid"), link.get(other_key)
                if cid and oid:
                    links_by_component[str(cid)].append((kind, names.get(str(oid), str(oid))))
                    if checkable and str(oid) not in names:
                        self.unresolved[str(cid)].append((kind, str(oid)))
        for agent in self.agents.values():
            uses: list[dict[str, Any]] = []

            def add(kind: str, value: Any, via: Component, uses: list[dict[str, Any]] = uses) -> None:
                if value not in (None, "", []):
                    uses.append({"kind": kind, "value": str(value), "via": via.name, "component_id": via.id})

            for c in agent.components:
                d = c.decoded
                if c.role == "action":
                    add("action_kind", d.get("calls"), c)
                    add("connector", d.get("connector"), c)
                    add("connection_reference", d.get("connection_reference"), c)
                    add("operation", d.get("operation"), c)
                    add("credential_mode", d.get("credential_mode"), c)
                    if d.get("flow_id"):
                        add("flow", flows.get(str(d["flow_id"]), d["flow_id"]), c)
                elif c.role == "knowledge source":
                    add("knowledge_type", d.get("source_type"), c)
                    add("knowledge_site", d.get("site"), c)
                    add("credential_mode", d.get("credential_mode"), c)
                elif c.role == "file":
                    add("file", d.get("file_name"), c)
                elif c.role == "topic":
                    for step in d.get("step_kinds") or {}:
                        add("topic_step", step, c)
                    for fid in d.get("flows") or []:
                        add("flow", flows.get(str(fid), fid), c)
                    for ref in d.get("connection_references") or []:
                        add("connection_reference", ref, c)
                        add("connector", decode.connector_from_reference(ref), c)
                    for url in d.get("http_urls") or []:
                        add("http_url", url, c)
                elif c.role == "instructions":
                    add("model", d.get("model"), c)
                for kind, value in links_by_component.get(c.id, []):
                    if not any(u["kind"] == kind and u["value"] == value and u["component_id"] == c.id for u in uses):
                        add(kind, value, c)
            agent.uses = uses

    # ------------------------------------------------------------ lookups
    def resolve(self, ref: str) -> tuple[Agent | None, dict[str, Any]]:
        """Find an agent by id, schema name or (part of) its name. Says how it matched."""
        ref = (ref or "").strip()
        low = ref.lower()
        if not ref:
            return None, {"error": "empty reference"}
        if low in self.agents:
            return self.agents[low], {"matched_by": "id"}
        agents = list(self.agents.values())
        for how in ("schema_name", "name"):
            exact = [a for a in agents if (a.schemaname if how == "schema_name" else a.name).lower() == low]
            if len(exact) == 1:
                return exact[0], {"matched_by": how}
            if len(exact) > 1:
                return None, {"error": f"{len(exact)} agents share this {how}", "candidates": [_cand(a) for a in exact]}
        partial = [a for a in agents if low in a.name.lower() or low in a.schemaname.lower()]
        if len(partial) == 1:
            return partial[0], {"matched_by": "partial name", "asked": ref}
        if partial:
            return None, {"error": "several agents match", "candidates": [_cand(a) for a in partial[:10]]}
        close = difflib.get_close_matches(low, [a.name.lower() for a in agents], n=5, cutoff=0.6)
        return None, {"error": "no agent matches", "did_you_mean": [_cand(a) for a in agents if a.name.lower() in close]}

    # ------------------------------------------------------------ analyses
    def find_using(self, what: str, kind: str | None = None) -> dict[str, Any]:
        needle = (what or "").strip().lower()
        hits: dict[str, dict[str, Any]] = {}
        values: Counter[tuple[str, str]] = Counter()
        for agent in self.agents.values():
            for u in agent.uses:
                if kind and u["kind"] != kind:
                    continue
                if needle and needle not in u["value"].lower():
                    continue
                entry = hits.setdefault(
                    agent.id,
                    {"agent": agent.name, "id": agent.id, "owner": agent.owner(), "published": agent.published, "matches": []},
                )
                match = {"kind": u["kind"], "value": u["value"], "via": u["via"]}
                if match not in entry["matches"]:
                    entry["matches"].append(match)
            for key in {(m["kind"], m["value"]) for m in hits.get(agent.id, {}).get("matches", [])}:
                values[key] += 1
        return {
            "agents_matched": len(hits),
            "agents_total": len(self.agents),
            "values": [{"kind": k, "value": v, "agents": n} for (k, v), n in values.most_common(60)],
            "agents": sorted(hits.values(), key=lambda h: h["agent"].lower()),
        }

    def search(self, text: str, limit: int = 25) -> list[dict[str, Any]]:
        needle = (text or "").strip().lower()
        out: list[dict[str, Any]] = []
        if not needle:
            return out
        comp_rows = {str(r.get("botcomponentid")): r for r in self.raw["botcomponent"]}
        for agent in self.agents.values():
            if needle in agent.name.lower() or needle in agent.schemaname.lower():
                out.append({"agent": agent.name, "agent_id": agent.id, "where": "agent name"})
            for c in agent.components:
                row = comp_rows.get(c.id, {})
                for where, hay in (("name", c.name), ("description", c.description or ""), ("definition", row.get("data") or "")):
                    pos = hay.lower().find(needle)
                    if pos >= 0:
                        snippet = _WS.sub(" ", hay[max(0, pos - 60) : pos + len(needle) + 90]).strip()
                        out.append(
                            {
                                "agent": agent.name,
                                "agent_id": agent.id,
                                "component": c.name,
                                "component_id": c.id,
                                "is": c.role,
                                "where": where,
                                "snippet": snippet,
                            }
                        )
                        break
                if len(out) >= limit:
                    return out
        return out

    def health(self, stale_days: int = 180) -> list[dict[str, Any]]:
        findings: list[dict[str, Any]] = []

        def flag(agent: Agent, rule: str, category: str, severity: str, detail: str) -> None:
            findings.append(
                {
                    "rule": rule,
                    "category": category,
                    "severity": severity,
                    "agent": agent.name,
                    "agent_id": agent.id,
                    "owner": agent.owner(),
                    "detail": detail,
                }
            )

        by_instructions: dict[str, list[Agent]] = defaultdict(list)
        for a in self.agents.values():
            s, row = a.settings, a.row
            reach = bool(a.by_role("action") or a.by_role("knowledge source") or a.by_role("file"))
            if row.get("authenticationmode") == 1:
                flag(
                    a,
                    "no_authentication",
                    "security",
                    "high" if reach else "medium",
                    "No sign in required" + (" while the agent has knowledge or actions." if reach else "."),
                )
            if row.get("accesscontrolpolicy") in (0, 3):
                flag(a, "open_to_any_user", "security", "medium", "Any user may chat with this agent.")
            for c in a.by_role("action"):
                if c.decoded.get("credential_mode") == "Maker":
                    flag(
                        a,
                        "maker_credentials",
                        "security",
                        "high",
                        f"Action '{c.name}' runs on the maker's own credentials for every user "
                        f"({c.decoded.get('connector') or c.decoded.get('calls')}).",
                    )
            http = sorted({u["value"] for u in a.uses if u["kind"] == "http_url"})
            if http:
                flag(a, "raw_http_calls", "security", "medium", "Topics call HTTP endpoints directly: " + ", ".join(http[:3]))
            if s.get("model_knowledge") and (a.by_role("knowledge source") or a.by_role("file")):
                flag(
                    a,
                    "model_knowledge_fallback",
                    "quality",
                    "low",
                    "May answer from general model knowledge next to its own sources.",
                )
            if s.get("web_search") or any(c.decoded.get("web_browsing") for c in a.by_role("instructions")):
                flag(a, "web_browsing", "security", "low", "Web browsing is switched on.")
            if str(s.get("content_moderation") or "").lower() == "low":
                flag(a, "low_content_moderation", "security", "medium", "Content moderation is set to low.")
            if not a.published:
                flag(a, "never_published", "lifecycle", "info", "Never published.")
            modified, published = parse_time(row.get("modifiedon")), parse_time(row.get("publishedon"))
            newest = max([t for t in [modified] + [parse_time(c.modified) for c in a.components] if t], default=None)
            if published and newest and (newest - published).total_seconds() > 300:
                flag(
                    a,
                    "unpublished_changes",
                    "lifecycle",
                    "low",
                    f"Changed {newest.date()} after the last publish on {published.date()}.",
                )
            if newest and (self.now - newest).days > stale_days:
                flag(a, "stale", "lifecycle", "low", f"No change since {newest.date()} ({(self.now - newest).days} days).")
            if row.get("statuscode") in (4, 5):
                flag(a, "not_provisioned", "lifecycle", "medium", f"Status: {label('bot.statuscode', row.get('statuscode'))}.")
            if str(s.get("last_publish_status") or "").lower() in ("failed", "failure"):
                flag(a, "last_publish_failed", "lifecycle", "medium", "The last publish operation failed.")
            if _DEFAULT_NAME.match(a.name.strip()):
                flag(a, "default_name", "hygiene", "low", f"Still carries a default name ('{a.name}').")
            text = a.instructions
            if not text and not any(t.decoded.get("origin") == "custom" for t in a.by_role("topic")):
                flag(a, "empty_agent", "hygiene", "low", "No instructions and no custom topics.")
            elif 0 < len(text) < 80:
                flag(a, "thin_instructions", "quality", "low", f"Instructions are only {len(text)} characters.")
            for c in a.by_role("action"):
                if not (c.decoded.get("model_description") or c.description):
                    flag(
                        a,
                        "action_without_description",
                        "quality",
                        "low",
                        f"Action '{c.name}' has no description for the orchestrator to choose it by.",
                    )
            for c in a.components:
                for kind, oid in self.unresolved.get(c.id, []):
                    flag(
                        a,
                        "unresolved_dependency",
                        "lifecycle",
                        "medium",
                        f"'{c.name}' is linked to a {kind.replace('_', ' ')} this identity cannot read ({oid}). "
                        "It may be deleted, or owned by someone else.",
                    )
            unknown = [c.name for c in a.components if c.role in ("unknown", "unparseable")]
            if unknown:
                flag(a, "undecoded_components", "model", "info", "Not decoded by this server version: " + ", ".join(unknown[:5]))
            if len(text) >= 80:
                by_instructions[digest(_WS.sub(" ", text.lower()))].append(a)
        for group in by_instructions.values():
            if len(group) > 1:
                names = ", ".join(sorted(g.name for g in group))
                for a in group:
                    flag(a, "duplicate_instructions", "hygiene", "low", f"Identical instructions in: {names}.")
        order = {"high": 0, "medium": 1, "low": 2, "info": 3}
        return sorted(findings, key=lambda f: (order[f["severity"]], f["rule"], f["agent"].lower()))

    def compare(self, a: Agent, b: Agent) -> dict[str, Any]:
        sa, sb = a.summary(), b.summary()
        skip = {"id", "name", "schema_name", "created", "modified", "published"}
        setting_diff = {k: {"a": sa[k], "b": sb[k]} for k in sa if k not in skip and sa[k] != sb[k]}
        ia, ib = a.instructions, b.instructions
        ratio = difflib.SequenceMatcher(None, ia, ib).ratio() if (ia or ib) else 1.0
        diff = list(difflib.unified_diff(ia.splitlines(), ib.splitlines(), a.name, b.name, lineterm="", n=1))[:60]

        def keyed(agent: Agent) -> dict[str, Component]:
            return {
                f"{c.role}:{c.schemaname[len(agent.schemaname) + 1 :] if c.schemaname.startswith(agent.schemaname + '.') else c.name}": c
                for c in agent.components
            }

        ka, kb = keyed(a), keyed(b)
        return {
            "a": {"name": a.name, "id": a.id},
            "b": {"name": b.name, "id": b.id},
            "settings_that_differ": setting_diff,
            "instructions_similarity": round(ratio, 3),
            "instructions_diff": diff,
            "only_in_a": sorted(k for k in ka if k not in kb)[:80],
            "only_in_b": sorted(k for k in kb if k not in ka)[:80],
            "in_both_but_different": sorted(k for k in ka if k in kb and ka[k].data_hash != kb[k].data_hash)[:80],
            "identical_components": sum(1 for k in ka if k in kb and ka[k].data_hash == kb[k].data_hash),
        }

    def diff(self, older: Inventory) -> dict[str, Any]:
        """What changed between an older inventory and this one."""
        added = [a for i, a in self.agents.items() if i not in older.agents]
        removed = [a for i, a in older.agents.items() if i not in self.agents]
        changed: list[dict[str, Any]] = []
        for i, now in self.agents.items():
            then = older.agents.get(i)
            if not then:
                continue
            sn, st = now.summary(), then.summary()
            settings = {k: {"was": st.get(k), "now": sn[k]} for k in sn if k not in ("modified",) and sn[k] != st.get(k)}
            cn, ct = {c.id: c for c in now.components}, {c.id: c for c in then.components}
            entry = {
                "agent": now.name,
                "id": i,
                "settings": settings,
                "components_added": [f"{c.role}: {c.name}" for k, c in cn.items() if k not in ct],
                "components_removed": [f"{c.role}: {c.name}" for k, c in ct.items() if k not in cn],
                "components_changed": [
                    f"{c.role}: {c.name}" for k, c in cn.items() if k in ct and c.data_hash != ct[k].data_hash
                ],
            }
            if any(entry[k] for k in ("settings", "components_added", "components_removed", "components_changed")):
                changed.append(entry)
        return {
            "from": older.source_info.get("as_of"),
            "to": self.source_info.get("as_of") or "now",
            "agents_added": [_cand(a) for a in added],
            "agents_removed": [_cand(a) for a in removed],
            "agents_changed": changed,
            "agents_unchanged": len(self.agents) - len(added) - len(changed),
        }


def _cand(a: Agent) -> dict[str, Any]:
    return {"name": a.name, "id": a.id, "schema_name": a.schemaname, "owner": a.owner()}
