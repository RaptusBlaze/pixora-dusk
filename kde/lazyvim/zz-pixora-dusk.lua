-- Managed by Pixora Theme Manager. Remove this file to restore your theme.
-- Keep the previous choice if the color scheme is no longer installed.
if #vim.api.nvim_get_runtime_file("colors/pixora-dusk.lua", false) == 0 then
  return {}
end

return {
  { "LazyVim/LazyVim", opts = { colorscheme = "pixora-dusk" } },
}
