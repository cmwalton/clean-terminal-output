# Clean Terminal Output - NVDA global plugin
# Strips terminal-cell whitespace from text on the clipboard.
#
# Workflow: review-copy text as normal (NVDA+f9 to set start, NVDA+f10 to copy),
# then press the Clean Terminal Output gesture. The clipboard is rewritten in
# place, cleaned, and ready to paste.
#
# Behavior is configurable in NVDA's settings under the "Clean Terminal Output"
# category: left-indent handling, blank-line collapsing, and whether the
# action speaks a confirmation.

import re

import globalPluginHandler
import api
import ui
import config
import gui
from gui.settingsDialogs import SettingsPanel
from scriptHandler import script
import wx

# Left-indent modes (stored as strings in config so they read clearly in the .ini).
INDENT_FLUSH = "flush"      # every line hard flush-left
INDENT_COMMON = "common"    # strip only the shared margin, keep relative indent
INDENT_LEAVE = "leave"      # don't touch leading whitespace

# config.conf spec for this addon's section.
CONFIG_SECTION = "cleanTerminalOutput"
CONFIG_SPEC = {
	"indentMode": 'string(default=flush)',
	"collapseBlankLines": 'boolean(default=true)',
	"speakConfirmation": 'boolean(default=true)',
}


def _strip_common_indent(lines):
	"""Remove the smallest shared leading-whitespace run from non-blank lines."""
	indents = []
	for line in lines:
		if line.strip():  # ignore blank/space-only lines when measuring
			indents.append(len(line) - len(line.lstrip()))
	if not indents:
		return lines
	common = min(indents)
	if common == 0:
		return lines
	return [line[common:] if line.strip() else line for line in lines]


def clean_text(raw, indent_mode=INDENT_FLUSH, collapse_blanks=True):
	"""Return raw with terminal-cell whitespace stripped.

	indent_mode controls leading whitespace:
		INDENT_FLUSH  - every line flush left
		INDENT_COMMON - strip the shared margin, keep relative indentation
		INDENT_LEAVE  - leave leading whitespace untouched
	Trailing whitespace is always stripped (it is pure terminal cell-fill).
	Space-only lines always become genuinely empty.
	collapse_blanks, when True, reduces runs of 2+ blank lines to one.
	"""
	lines = re.split(r"\r\n|\r|\n", raw)

	# Trailing whitespace is always noise; strip it from every line first.
	# A space-only line collapses to "".
	lines = [line.rstrip() for line in lines]

	if indent_mode == INDENT_FLUSH:
		lines = [line.lstrip() for line in lines]
	elif indent_mode == INDENT_COMMON:
		lines = _strip_common_indent(lines)
	# INDENT_LEAVE: leave leading whitespace as-is.

	text = "\n".join(lines)

	if collapse_blanks:
		text = re.sub(r"\n{3,}", "\n\n", text)

	return text.strip()


class CleanTerminalOutputSettingsPanel(SettingsPanel):
	# Title shown for this category in the NVDA Settings dialog.
	title = _("Clean Terminal Output")

	def makeSettings(self, settingsSizer):
		helper = gui.guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
		conf = config.conf[CONFIG_SECTION]

		# Left-indent handling: a labeled choice control.
		self._indentLabels = [
			_("Flush left (remove all leading spaces)"),
			_("Strip shared margin only (keep relative indentation)"),
			_("Leave leading spaces alone"),
		]
		self._indentValues = [INDENT_FLUSH, INDENT_COMMON, INDENT_LEAVE]
		self.indentChoice = helper.addLabeledControl(
			_("Left &indentation:"),
			wx.Choice,
			choices=self._indentLabels,
		)
		current = conf["indentMode"]
		if current not in self._indentValues:
			current = INDENT_FLUSH
		self.indentChoice.SetSelection(self._indentValues.index(current))

		# Collapse blank lines: a checkbox.
		self.collapseCheckbox = helper.addItem(
			wx.CheckBox(self, label=_("&Collapse runs of blank lines"))
		)
		self.collapseCheckbox.SetValue(conf["collapseBlankLines"])

		# Spoken confirmation: a checkbox.
		self.speakCheckbox = helper.addItem(
			wx.CheckBox(self, label=_("&Speak a confirmation after cleaning"))
		)
		self.speakCheckbox.SetValue(conf["speakConfirmation"])

	def onSave(self):
		conf = config.conf[CONFIG_SECTION]
		conf["indentMode"] = self._indentValues[self.indentChoice.GetSelection()]
		conf["collapseBlankLines"] = self.collapseCheckbox.GetValue()
		conf["speakConfirmation"] = self.speakCheckbox.GetValue()


class GlobalPlugin(globalPluginHandler.GlobalPlugin):

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		# Register this addon's config spec so config.conf[CONFIG_SECTION] works
		# and defaults are applied.
		config.conf.spec[CONFIG_SECTION] = CONFIG_SPEC
		# Add our panel to the NVDA Settings dialog.
		gui.settingsDialogs.NVDASettingsDialog.categoryClasses.append(
			CleanTerminalOutputSettingsPanel
		)

	def terminate(self):
		# Clean removal of the settings panel when the addon unloads.
		try:
			gui.settingsDialogs.NVDASettingsDialog.categoryClasses.remove(
				CleanTerminalOutputSettingsPanel
			)
		except ValueError:
			pass
		super().terminate()

	@script(
		# Description shows up in NVDA's Input Gestures dialog so the key is rebindable.
		description=_("Cleans whitespace from the text on the clipboard"),
		category=_("Clean Terminal Output"),
		gesture="kb:NVDA+shift+c",
	)
	def script_cleanTerminalOutput(self, gesture):
		conf = config.conf[CONFIG_SECTION]
		speak = conf["speakConfirmation"]

		def notify(message):
			# Errors always speak; routine success respects the preference.
			if speak:
				ui.message(message)

		try:
			raw = api.getClipData()
		except Exception:
			ui.message(_("Clipboard has no text to clean"))
			return

		if not raw:
			ui.message(_("Clipboard is empty"))
			return

		cleaned = clean_text(
			raw,
			indent_mode=conf["indentMode"],
			collapse_blanks=conf["collapseBlankLines"],
		)

		if not cleaned:
			ui.message(_("Nothing left after cleaning"))
			return

		if cleaned == raw:
			notify(_("Clipboard was already clean"))
			return

		if api.copyToClip(cleaned):
			notify(_("Clipboard cleaned"))
		else:
			ui.message(_("Could not update the clipboard"))
