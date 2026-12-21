-- Lualine discovers this file through its "auto" theme.
local p = vim.g.pixora_dusk_palette
if not p then
  return nil -- Keep Lualine's generated colors for the classic palette.
end

local function mode(accent)
  local plain = p.name == "graphite"
  return {
    a = { fg = plain and accent or p.panel, bg = plain and p.panel or accent, gui = "bold" },
    b = { fg = p.green, bg = p.panel },
    c = { fg = p.fg, bg = p.panel },
    y = { fg = p.muted, bg = p.panel },
    z = { fg = p.accent, bg = plain and p.panel or p.popup },
  }
end

return {
  normal = mode(p.accent),
  insert = mode(p.name == "espresso" and p.green or p.mint),
  visual = mode(p.violet),
  replace = mode(p.red),
  command = mode(p.blue),
  terminal = mode(p.mint),
  inactive = mode(p.muted),
}
