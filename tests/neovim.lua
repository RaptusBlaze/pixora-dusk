-- Run from the checkout root with nvim --headless -u NONE -i NONE -l tests/neovim.lua
vim.opt.runtimepath:prepend("extras/nvim/site")
vim.g.pixora_dusk_variant = "classic"
vim.o.background = "light"
vim.o.termguicolors = true

local kitty = {}
for line in io.lines("extras/kitty/themes/Pixora Dusk.conf") do
  local key, color = line:match("^(%w[%w_]*)%s+(#%x+)$")
  if key then
    kitty[key] = color
  end
end

local function check(group, attr, color)
  local hl = vim.api.nvim_get_hl(0, { name = group, link = false })
  assert(hl[attr] == tonumber(color:sub(2), 16), group .. "." .. attr)
end

-- Reload after a theme switch to catch stale highlights and links.
for _, previous in ipairs({ "default", "desert" }) do
  vim.cmd.colorscheme(previous)
  vim.cmd.colorscheme("pixora-dusk")
  assert(vim.g.colors_name == "pixora-dusk" and vim.o.background == "dark")
  check("Normal", "bg", kitty.background)
  check("Normal", "fg", kitty.foreground)
  check("Cursor", "bg", kitty.cursor)
  check("Visual", "bg", kitty.selection_background)
  check("@string", "fg", kitty.color2)
  check("@keyword", "fg", kitty.color5)
  check("@lsp.type.function", "fg", kitty.url_color)
  check("DiagnosticUnderlineError", "sp", kitty.color1)
  check("DiagnosticWarn", "fg", kitty.color3)
  for i = 0, 15 do
    assert(vim.g["terminal_color_" .. i] == kitty["color" .. i], "ANSI color " .. i)
  end
end


for _, name in ipairs({ "Plum", "Graphite", "Espresso" }) do
  vim.g.pixora_dusk_variant = name:lower()
  vim.cmd.colorscheme("pixora-dusk")
  local palette = {}
  for line in io.lines("extras/kitty/themes/Pixora Dusk " .. name .. ".conf") do
    local key, color = line:match("^(%w[%w_]*)%s+(#%x+)$")
    if key then
      palette[key] = color
    end
  end
  check("Normal", "bg", palette.background)
  check("Normal", "fg", palette.foreground)
  check("StatusLine", "bg", palette.tab_bar_background)
  for i = 0, 15 do
    assert(vim.g["terminal_color_" .. i] == palette["color" .. i], name .. " ANSI " .. i)
  end
  local bar = dofile("extras/nvim/site/lua/lualine/themes/pixora-dusk.lua")
  for _, sections in pairs(bar) do
    assert(sections.c.bg == palette.tab_bar_background and sections.c.fg == palette.foreground)
    assert(sections.z.fg == palette.active_tab_foreground)
  end
  local insert = bar.insert.a
  assert((name == "Graphite" and insert.fg or insert.bg) == (name == "Espresso" and palette.color2 or palette.color6))
end
vim.g.pixora_dusk_variant = "classic"
vim.cmd.colorscheme("pixora-dusk")
assert(vim.g.pixora_dusk_palette == nil)
