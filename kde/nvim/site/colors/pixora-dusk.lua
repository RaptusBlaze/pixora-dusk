-- Pixora Dusk · CC-BY-4.0
-- A standalone colorscheme sharing the Kitty and Konsole palette.
vim.o.background = "dark"
vim.cmd("highlight clear")
vim.g.colors_name = "pixora-dusk"

local classic = {
  bg = "#211e29", fg = "#f5ecdf", panel = "#191621", line = "#292534",
  popup = "#373042", border = "#3e3546", muted = "#b6abc3", sky = "#8fd3ff",
  selection = "#365982", shadow = "#51485b", grey = "#928599", silver = "#e3d9cf",
  red = "#f68181", green = "#91db69", gold = "#fbb954", blue = "#76b9ff",
  violet = "#cdaafc", mint = "#70dacf", ivory = "#fff1cd",
  rose = "#ffaba5", lime = "#b7ee91", yellow = "#ffdc8b", ice = "#a3d9ff",
  lilac = "#e5c7ff", foam = "#98f4df",
}

-- A per-session override takes precedence over the Theme Manager selection.
local variants = {
  plum = {
    bg = "#211e29", panel = "#211c2b", popup = "#393044", fg = "#f1e7db",
    muted = "#baacc6", red = "#ed9891", green = "#a4c991", gold = "#efbd73",
    blue = "#91bce4", violet = "#c5a5df", mint = "#80cec1", accent = "#efbd73",
    shadow = "#554b61", grey = "#998da8", rose = "#ffb1ab", lime = "#bfe1a6",
    yellow = "#ffd596", ice = "#b3d7fa", lilac = "#dcc2f4", foam = "#a2e2da",
    ivory = "#fff2de", selection = "#443852", line = "#302938",
  },
  graphite = {
    bg = "#1c212a", panel = "#191e27", popup = "#29313f", fg = "#dee5ed",
    muted = "#a3b2c5", red = "#e58e97", green = "#96c2ab", gold = "#dfbe91",
    blue = "#98badb", violet = "#b4aed6", mint = "#87c9d5", accent = "#a7c8ec",
    shadow = "#4b5667", grey = "#899aaf", rose = "#f6a8b1", lime = "#b3dac5",
    yellow = "#f5d6a8", ice = "#b8d6f1", lilac = "#d3c9f3", foam = "#a5e0e9",
    ivory = "#f2f6fc", selection = "#334961", line = "#242c38",
  },
  espresso = {
    bg = "#28231f", panel = "#241f1d", popup = "#40352d", fg = "#f1e3c9",
    muted = "#c1ae95", red = "#e98772", green = "#b3c18b", gold = "#ebba72",
    blue = "#94babc", violet = "#d2a0a5", mint = "#91c5a9", accent = "#f2b080",
    shadow = "#5c5044", grey = "#a79882", rose = "#fba390", lime = "#cfdba5",
    yellow = "#ffd290", ice = "#b1d5d4", lilac = "#e9bbbd", foam = "#b5debf",
    ivory = "#fff0d6", selection = "#594333", line = "#352d27",
  },
}
local choice = vim.g.pixora_dusk_variant
if not choice then
  local file = io.open(vim.fn.stdpath("data") .. "/pixora/terminal-variant", "r")
  if file then
    choice = file:read("*l")
    file:close()
  end
end
local p = variants[choice] or classic
if p ~= classic then
  p.name = choice
  p.sky, p.silver, p.border = p.blue, p.fg, p.popup
end

vim.g.pixora_dusk_palette = variants[choice]

local ansi = {
  p.shadow, p.red, p.green, p.gold, p.blue, p.violet, p.mint, p.silver,
  p.grey, p.rose, p.lime, p.yellow, p.ice, p.lilac, p.foam, p.ivory,
}
for i, color in ipairs(ansi) do
  vim.g["terminal_color_" .. (i - 1)] = color
end

local hi = function(name, attrs)
  vim.api.nvim_set_hl(0, name, attrs)
end

hi("Normal", { fg = p.fg, bg = p.bg })
hi("NormalFloat", { fg = p.fg, bg = p.popup })
hi("FloatBorder", { fg = p.sky, bg = p.popup })
hi("WinSeparator", { fg = p.shadow })
hi("Cursor", { fg = p.bg, bg = p.gold })
hi("CursorLine", { bg = p.line })
hi("CursorColumn", { link = "CursorLine" })
hi("ColorColumn", { bg = p.border })
hi("LineNr", { fg = p.grey })
hi("CursorLineNr", { fg = p.gold, bold = true })
hi("SignColumn", { fg = p.muted })
hi("FoldColumn", { link = "SignColumn" })
hi("Folded", { fg = p.muted, bg = p.popup })
hi("NonText", { fg = p.shadow })
hi("Whitespace", { link = "NonText" })
hi("SpecialKey", { fg = p.grey })
hi("Conceal", { fg = p.muted })
hi("Visual", { fg = p.ivory, bg = p.selection })
hi("Search", { fg = p.bg, bg = p.mint })
hi("CurSearch", { fg = p.bg, bg = p.gold, bold = true })
hi("IncSearch", { link = "CurSearch" })
hi("MatchParen", { fg = p.yellow, bg = p.shadow, bold = true })
hi("StatusLine", p == classic and { fg = p.bg, bg = p.sky, bold = true } or { fg = p.fg, bg = p.panel })
hi("StatusLineNC", { fg = p.silver, bg = p.border })
hi("TabLine", { link = "StatusLineNC" })
hi("TabLineSel", p == classic and { link = "StatusLine" } or { fg = p.accent, bg = p.popup, bold = true })
hi("TabLineFill", { bg = p.panel })
hi("WinBar", { fg = p.sky, bg = p.line, bold = true })
hi("WinBarNC", { link = "StatusLineNC" })
hi("Pmenu", { link = "NormalFloat" })
hi("PmenuSel", { link = "Visual" })
hi("PmenuSbar", { bg = p.border })
hi("PmenuThumb", { bg = p.grey })
hi("WildMenu", { link = "Visual" })
hi("Directory", { fg = p.sky })
hi("Title", { fg = p.gold, bold = true })
hi("Question", { fg = p.mint })
hi("ModeMsg", { fg = p.gold, bold = true })
hi("MoreMsg", { link = "Question" })
hi("ErrorMsg", { fg = p.red, bold = true })
hi("WarningMsg", { fg = p.gold })

-- Syntax groups also supply Neovim's default Tree-sitter and LSP links.
hi("Comment", { fg = p.muted, italic = true })
hi("Constant", { fg = p.gold })
hi("String", { fg = p.green })
hi("Character", { link = "String" })
hi("Identifier", { fg = p.fg })
hi("Function", { fg = p.sky })
hi("Statement", { fg = p.violet })
hi("Operator", { fg = p.rose })
hi("PreProc", { fg = p.lilac })
hi("Type", { fg = p.mint })
hi("Special", { fg = p.yellow })
hi("Delimiter", { fg = p.silver })
hi("Underlined", { fg = p.blue, underline = true })
hi("Ignore", { fg = p.grey })
hi("Error", { fg = p.red, underline = true })
hi("Todo", { fg = p.bg, bg = p.gold, bold = true })
hi("@variable", { link = "Identifier" })
hi("@variable.parameter", { fg = p.ivory })
hi("@variable.member", { fg = p.ice })
hi("@property", { link = "@variable.member" })
hi("@type.builtin", { link = "Type" })
hi("@function.builtin", { fg = p.blue })
hi("@punctuation", { link = "Delimiter" })
hi("@markup.raw", { link = "String" })
hi("@markup.link", { link = "Underlined" })

hi("Added", { fg = p.green })
hi("Changed", { fg = p.sky })
hi("Removed", { fg = p.red })
hi("DiffAdd", { bg = "#283c35" })
hi("DiffChange", { bg = "#303449" })
hi("DiffText", { bg = p.selection, bold = true })
hi("DiffDelete", { fg = p.rose, bg = "#492e3d" })
hi("LspReferenceText", { bg = p.border })
hi("LspReferenceRead", { link = "LspReferenceText" })
hi("LspReferenceWrite", { bg = p.border, underline = true })
hi("LspInlayHint", { fg = p.muted, bg = p.line })

local diagnostics = { Error = p.red, Warn = p.gold, Info = p.sky, Hint = p.mint, Ok = p.green }
for kind, color in pairs(diagnostics) do
  hi("Diagnostic" .. kind, { fg = color })
  hi("DiagnosticUnderline" .. kind, { sp = color, undercurl = true })
end
hi("DiagnosticUnnecessary", { fg = p.grey })
hi("DiagnosticDeprecated", { strikethrough = true })
hi("SpellBad", { sp = p.red, undercurl = true })
hi("SpellCap", { sp = p.sky, undercurl = true })
hi("SpellLocal", { sp = p.mint, undercurl = true })
hi("SpellRare", { sp = p.violet, undercurl = true })
