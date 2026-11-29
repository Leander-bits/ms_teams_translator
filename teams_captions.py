"""Read Microsoft Teams desktop live captions from Windows UI Automation."""

import argparse
from dataclasses import dataclass
from enum import Enum
import os
from pathlib import Path
import re
import sys
import time


POLL_SECONDS = 0.2
WINDOW_SCAN_SECONDS = 1.0
MEETING_CONTROL = re.compile(r"(?:(?:call)?hangup|leave(?:meeting|call)|endcall|callend)(?:button)?")
CAPTION_PANE = re.compile(
    r"(?:closed|live)?captions?(?:renderer(?:wrapper)?|pane|panel|region|list|container|wrapper|root|v2)?"
)
CAPTION_ROW = re.compile(r"(?:closed|live)?captions?(?:row|item|line|entry|utterance)(?:\d+)?")
CAPTION_TEXT = re.compile(r"(?:closed|live)?captions?(?:text|content|body)|utterancetext")
SPEAKER = re.compile(r"(?:(?:closed|live)?caption)?(?:speaker|author|display)(?:name|displayname)?|captionname")
METADATA = re.compile(r"(?:caption)?(?:timestamp|avatar|badge)")
PANE_ROLES = {"Custom", "Document", "Group", "List", "Pane"}
LEAVE_LABELS = {
    "leave", "leave call", "leave meeting", "hang up", "verlassen",
    "besprechung verlassen", "anruf beenden", "\u79bb\u5f00", "\u79bb\u5f00\u4f1a\u8bae", "\u6302\u65ad",
}
# Escaped labels match Chinese Teams controls. They are never shown as application labels.
LIVE_CAPTION_LABELS = {"live captions", "closed captions", "liveuntertitel", "\u5b9e\u65f6\u5b57\u5e55", "\u5373\u6642\u5b57\u5e55"}
PANE_LABELS = LIVE_CAPTION_LABELS | {"captions", "untertitel", "\u5b57\u5e55"}
SHOW_LABELS = {
    "show live captions", "turn on live captions", "turn on captions",
    "liveuntertitel anzeigen", "liveuntertitel aktivieren", "\u663e\u793a\u5b9e\u65f6\u5b57\u5e55", "\u6253\u5f00\u5b9e\u65f6\u5b57\u5e55",
}
HIDE_LABELS = {
    "hide live captions", "turn off live captions", "turn off captions",
    "liveuntertitel ausblenden", "liveuntertitel deaktivieren", "\u9690\u85cf\u5b9e\u65f6\u5b57\u5e55", "\u5173\u95ed\u5b9e\u65f6\u5b57\u5e55",
}
CONTROL_ROLES = {"Button", "CheckBox", "MenuItem"}
TEAMS_CAPTION_TOOLBAR_BUTTON = "closed-captions-button"
TEAMS_COMPACT_CAPTION_ROW_CLASS = "fui-ChatMessageCompact__body"


class CaptionState(Enum):
    WAITING = "Waiting for a Teams meeting window."
    OFF = "Live captions are off."
    ON = "Live captions are on."
    UNKNOWN = "Live captions state is unknown."


@dataclass(frozen=True)
class UiNode:
    role: str
    automation_id: str = ""
    class_name: str = ""
    name: str = ""
    identity: tuple[int, ...] = ()
    children: tuple["UiNode", ...] = ()
    offscreen: bool = False
    toggled: bool | None = None

    @property
    def label(self) -> str:
        return self.name.strip().casefold()

    def matches(self, pattern: re.Pattern[str]) -> bool:
        identifiers = (self.automation_id, *self.class_name.split())
        return any(pattern.fullmatch(re.sub(r"[^a-z0-9]", "", value.casefold())) for value in identifiers)


@dataclass(frozen=True)
class Caption:
    identity: tuple[int, ...]
    text: str
    speaker: str = ""


@dataclass(frozen=True)
class Snapshot:
    state: CaptionState
    window: int = 0
    captions: tuple[Caption, ...] = ()
    detail: str = ""


def walk(node: UiNode):
    yield node
    for child in node.children:
        yield from walk(child)


def is_meeting(nodes: list[UiNode]) -> bool:
    return any(
        node.role == "Button" and not node.offscreen
        and (node.matches(MEETING_CONTROL) or node.label in LEAVE_LABELS)
        for node in nodes
    )


def caption_panes(nodes: list[UiNode]) -> list[UiNode]:
    candidates = [
        node for node in nodes
        if node.role in PANE_ROLES and not node.offscreen
        and (node.matches(CAPTION_PANE) or node.label in PANE_LABELS)
    ]
    nested = {id(child) for candidate in candidates for child in walk(candidate) if child is not candidate}
    return [candidate for candidate in candidates if id(candidate) not in nested]


def named_text(node: UiNode) -> str:
    if node.name.strip():
        return " ".join(node.name.splitlines()).strip()
    return " ".join(
        child.name.strip() for child in walk(node)
        if child.role == "Text" and child.name.strip() and not child.children
    )


def read_caption_rows(pane: UiNode):
    for child in pane.children:
        if child.identity and TEAMS_COMPACT_CAPTION_ROW_CLASS in child.class_name.split():
            row = read_compact_caption_row(child)
            if row:
                yield row
            continue
        if child.identity and (child.role == "ListItem" or child.matches(CAPTION_ROW)):
            row = read_caption_row(child)
            if row:
                yield row
                continue
        if child.identity and child.matches(CAPTION_TEXT):
            text = named_text(child)
            if text:
                yield Caption(child.identity, text)
                continue
        yield from read_caption_rows(child)


def read_compact_caption_row(row: UiNode) -> Caption | None:
    # The Teams captions pane exposes attribution first, followed by spoken text.
    parts = [named_text(child) for child in row.children if child.role == "Text"]
    if len(parts) < 2:
        return None
    speaker, *segments = parts
    text = " ".join(part for part in segments if part)
    if text:
        return Caption(row.identity, text, speaker)
    return None


def read_caption_row(row: UiNode) -> Caption | None:
    descendants = list(walk(row))[1:]
    speakers = [node for node in descendants if node.matches(SPEAKER)]
    speaker = next((text for node in speakers if (text := named_text(node))), "")
    body = next((text for node in descendants if node.matches(CAPTION_TEXT) and (text := named_text(node))), "")
    if not body:
        metadata = [node for node in descendants if node.matches(METADATA)]
        excluded = {id(child) for node in speakers + metadata for child in walk(node)}
        body = " ".join(
            node.name.strip() for node in descendants if node.role == "Text"
            and not node.children and id(node) not in excluded and node.name.strip()
        )
    if not descendants:
        body = named_text(row)
    if body:
        return Caption(row.identity, body, speaker)
    return None


def classify_window(root: UiNode, window: int) -> Snapshot | None:
    nodes = list(walk(root))
    if not is_meeting(nodes):
        return None
    panes = caption_panes(nodes)
    if panes:
        captions = tuple(caption for pane in panes for caption in read_caption_rows(pane))
        return Snapshot(CaptionState.ON, window, captions)

    controls = [node for node in nodes if node.role in CONTROL_ROLES and not node.offscreen]
    labels = {node.label for node in controls}
    toggles = {node.toggled for node in controls if node.label in LIVE_CAPTION_LABELS and node.toggled is not None}
    if labels & HIDE_LABELS or toggles == {True}:
        return Snapshot(CaptionState.ON, window, detail="Caption control found; caption text region unavailable.")
    if labels & SHOW_LABELS or toggles == {False}:
        return Snapshot(CaptionState.OFF, window)
    if any(node.automation_id == TEAMS_CAPTION_TOOLBAR_BUTTON for node in controls):
        return Snapshot(CaptionState.OFF, window)
    return Snapshot(CaptionState.UNKNOWN, window, detail="Caption region is not exposed. Check the Teams captions menu.")


class CaptionStream:
    """Keep utterance identity independent of caption wording and visible position."""

    def __init__(self):
        self.window = 0
        self.utterances: dict[tuple[int, ...], tuple[int, Caption]] = {}

    def accept(self, snapshot: Snapshot):
        if snapshot.state is not CaptionState.ON:
            return
        if self.window != snapshot.window:
            self.window = snapshot.window
            self.utterances.clear()
        for caption in snapshot.captions:
            previous = self.utterances.get(caption.identity)
            if previous and previous[1].text == caption.text and previous[1].speaker == caption.speaker:
                continue
            number = previous[0] if previous else len(self.utterances) + 1
            self.utterances[caption.identity] = (number, caption)
            yield (number, previous is not None, caption)


class TeamsUia:
    def __init__(self):
        # Initialize COM on the only thread that accesses UI Automation.
        sys.coinit_flags = 0
        from comtypes import COMError
        from comtypes.client import CreateObject, GetModule
        from ctypes import WinDLL
        from ctypes.wintypes import BOOL, HWND

        self.com_error = COMError
        self.uia = GetModule(str(Path(os.environ["SystemRoot"]) / "System32" / "UIAutomationCore.dll"))
        uia = self.uia
        self.client = CreateObject(uia.CUIAutomation, interface=uia.IUIAutomation)
        self.root = self.client.GetRootElement()
        self.window_condition = self.client.CreatePropertyCondition(uia.UIA_ClassNamePropertyId, "TeamsWebView")
        self.cache = self.client.CreateCacheRequest()
        self.cache.TreeFilter = self.client.RawViewCondition
        self.cache.TreeScope = uia.TreeScope_Subtree
        for prop in (
            "AutomationId", "ClassName", "ControlType", "Name", "RuntimeId", "IsOffscreen",
            "IsTogglePatternAvailable", "ToggleToggleState",
        ):
            self.cache.AddProperty(getattr(uia, f"UIA_{prop}PropertyId"))
        self.roles = {
            getattr(uia, f"UIA_{role}ControlTypeId"): role for role in (
                "Button", "CheckBox", "Custom", "Document", "Group", "List",
                "ListItem", "MenuItem", "Pane", "Text",
            )
        }
        self.is_minimized = WinDLL("user32").IsIconic
        self.is_minimized.argtypes = (HWND,)
        self.is_minimized.restype = BOOL
        self.window = 0
        self.next_scan = 0.0
        self.last_snapshot = Snapshot(CaptionState.WAITING)

    def read_node(self, element) -> UiNode:
        children = element.GetCachedChildren()
        role = self.roles.get(element.CachedControlType, "Other")
        name = element.CachedName or ""
        toggled = None
        if role in CONTROL_ROLES and name.strip().casefold() in LIVE_CAPTION_LABELS:
            if element.GetCachedPropertyValue(self.uia.UIA_IsTogglePatternAvailablePropertyId):
                state = element.GetCachedPropertyValue(self.uia.UIA_ToggleToggleStatePropertyId)
                if state in (self.uia.ToggleState_Off, self.uia.ToggleState_On):
                    toggled = state == self.uia.ToggleState_On
        return UiNode(
            role=role,
            automation_id=element.CachedAutomationId or "",
            class_name=element.CachedClassName or "",
            name=name,
            identity=tuple(element.GetCachedPropertyValue(self.uia.UIA_RuntimeIdPropertyId) or ()),
            children=tuple(self.read_node(children.GetElement(i)) for i in range(children.Length)) if children else (),
            offscreen=bool(element.CachedIsOffscreen),
            toggled=toggled,
        )

    def read_window(self, window: int) -> Snapshot | None:
        if self.is_minimized(window):
            return None
        tree = self.client.ElementFromHandleBuildCache(window, self.cache)
        if tree:
            return classify_window(self.read_node(tree), window)
        return None

    def enable_captions(self, window: int) -> bool:
        snapshot = self.read_window(window)
        if snapshot is None:
            return False
        if snapshot.state is not CaptionState.OFF:
            return snapshot.state is CaptionState.ON

        uia = self.uia
        root = self.client.ElementFromHandle(window)
        show_condition = self.client.CreatePropertyConditionEx(
            uia.UIA_NamePropertyId, "Show live captions", uia.PropertyConditionFlags_IgnoreCase,
        )
        for label in sorted(SHOW_LABELS - {"show live captions"}):
            condition = self.client.CreatePropertyConditionEx(
                uia.UIA_NamePropertyId, label, uia.PropertyConditionFlags_IgnoreCase,
            )
            show_condition = self.client.CreateOrCondition(show_condition, condition)

        acted = self.activate_show_label(root, show_condition)
        if not acted:
            toolbar_condition = self.client.CreatePropertyCondition(
                uia.UIA_AutomationIdPropertyId, TEAMS_CAPTION_TOOLBAR_BUTTON,
            )
            toolbar = root.FindFirst(uia.TreeScope_Descendants, toolbar_condition)
            if not self.activate_caption_control(toolbar, expand=True):
                return False

        deadline = time.monotonic() + 1.8
        while time.monotonic() < deadline:
            snapshot = self.read_window(window)
            if snapshot is None:
                return False
            if snapshot.state is CaptionState.ON:
                return True
            if not acted:
                acted = self.activate_show_label(root, show_condition)
            time.sleep(0.08)
        return False

    def activate_show_label(self, root, condition) -> bool:
        uia = self.uia
        matches = root.FindAll(uia.TreeScope_Descendants, condition)
        for index in range(matches.Length):
            control = matches.GetElement(index)
            for _ in range(3):
                if not control:
                    break
                if self.activate_caption_control(control):
                    return True
                control = self.client.RawViewWalker.GetParentElement(control)
        return False

    def activate_caption_control(self, control, *, expand: bool = False) -> bool:
        uia = self.uia
        if not control or control.CurrentIsOffscreen or not control.CurrentIsEnabled:
            return False
        if self.roles.get(control.CurrentControlType) not in CONTROL_ROLES:
            return False
        if control.GetCurrentPropertyValue(uia.UIA_IsInvokePatternAvailablePropertyId):
            pattern = control.GetCurrentPattern(uia.UIA_InvokePatternId)
            pattern.QueryInterface(uia.IUIAutomationInvokePattern).Invoke()
            return True
        if expand and control.GetCurrentPropertyValue(uia.UIA_IsExpandCollapsePatternAvailablePropertyId):
            pattern = control.GetCurrentPattern(uia.UIA_ExpandCollapsePatternId)
            pattern.QueryInterface(uia.IUIAutomationExpandCollapsePattern).Expand()
            return True
        if control.GetCurrentPropertyValue(uia.UIA_IsTogglePatternAvailablePropertyId):
            pattern = control.GetCurrentPattern(uia.UIA_TogglePatternId)
            toggle = pattern.QueryInterface(uia.IUIAutomationTogglePattern)
            if toggle.CurrentToggleState == uia.ToggleState_Off:
                toggle.Toggle()
                return True
        return False

    def discover(self) -> Snapshot:
        windows = self.root.FindAll(self.uia.TreeScope_Children, self.window_condition)
        candidates = []
        minimized = False
        for index in range(windows.Length):
            window = windows.GetElement(index).CurrentNativeWindowHandle
            if not window:
                continue
            if self.is_minimized(window):
                minimized = True
                continue
            result = self.read_window(window)
            if result is not None:
                candidates.append(result)
        if len(candidates) > 1:
            return Snapshot(CaptionState.UNKNOWN, detail="Multiple Teams meeting windows are visible; keep one open.")
        if candidates:
            self.window = candidates[0].window
            return candidates[0]
        detail = "Restore the Teams meeting window to read captions." if minimized else ""
        return Snapshot(CaptionState.WAITING, detail=detail)

    def poll(self) -> Snapshot:
        try:
            if self.window:
                if self.is_minimized(self.window):
                    return Snapshot(CaptionState.UNKNOWN, self.window, detail="Restore the Teams meeting window to read captions.")
                result = self.read_window(self.window)
                if result is not None:
                    return result
                self.window = 0
                self.next_scan = 0.0
            now = time.monotonic()
            if now >= self.next_scan:
                self.next_scan = now + WINDOW_SCAN_SECONDS
                self.last_snapshot = self.discover()
            return self.last_snapshot
        except self.com_error as error:
            self.window = 0
            self.next_scan = 0.0
            return Snapshot(CaptionState.UNKNOWN, detail=f"UI Automation read failed (0x{error.hresult & 0xffffffff:08x}); retrying.")


def run(reader, *, probe: bool, once: bool) -> None:
    stream = CaptionStream()
    last_status = None
    while True:
        started = time.monotonic()
        snapshot = reader.poll()
        status = (snapshot.state, snapshot.detail)
        if status != last_status:
            print(" ".join(filter(None, (snapshot.state.value, snapshot.detail))), file=sys.stderr, flush=True)
            last_status = status
        for number, updated, caption in stream.accept(snapshot):
            prefix = f"[update {number}] " if updated else ""
            if probe:
                speaker_status = "speaker available" if caption.speaker else "speaker unavailable"
                prefix = f"[{number}; {speaker_status}] {prefix}"
            print(prefix + caption.text, flush=True)
        if once:
            return
        time.sleep(max(0, POLL_SECONDS - (time.monotonic() - started)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true", help="Show caption row numbers and speaker availability.")
    parser.add_argument("--once", action="store_true", help="Read one snapshot and exit.")
    parser.add_argument("--desktop", action="store_true", help="Launch the bilingual desktop recorder.")
    options = parser.parse_args()
    if sys.platform != "win32":
        parser.exit(2, "This tool requires the Microsoft Teams desktop app on Windows.\n")
    if options.desktop:
        if options.probe or options.once:
            parser.error("--desktop cannot be used with --probe or --once")
        from desktop import launch_desktop

        launch_desktop()
        return 0
    try:
        reader = TeamsUia()
    except (ImportError, OSError) as error:
        parser.exit(1, f"Unable to start Windows UI Automation: {error}\n")
    try:
        run(reader, probe=options.probe, once=options.once)
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
