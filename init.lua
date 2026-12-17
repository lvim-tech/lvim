-- Entry point for LVIM IDE.
-- Initialises the global _G.LVIM namespace, validates the Neovim version,
-- and delegates all further setup to the core module.
-- Enable Neovim's built-in Lua module bytecode cache. Without it every require() is recompiled
-- from source on each startup. Must run before any require().
vim.loader.enable()

---@type LvimNamespace
_G.LVIM = { _float_index = 1 }
_G.LVIM.nvim_version = vim.version()
-- Startup marker for the dashboard's load-time stat.
_G.LVIM.start_time = vim.uv.hrtime()

-- MINIMUM 0.13: the floor of the whole lvim-* plugin set this config loads.
--
-- `vim.fn.has`, NOT `vim.version.ge`: a development build calls itself `0.14.0-dev`, and by semver
-- a pre-release sorts BELOW its release — so a version compare would reject the nightly of the very
-- version it asks for. `has("nvim-0.13")` answers the question actually being asked: "does this
-- Neovim have 0.13's features".
if vim.fn.has("nvim-0.13") == 1 then
    require("core")
else
    print("LVIM IDE requires Neovim >= 0.13")
end

-- vim: foldmethod=indent foldlevel=1
