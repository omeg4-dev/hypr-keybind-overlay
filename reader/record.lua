-- Runs a Hyprland Lua config against a stand-in `hl` that only writes down what was bound.
--   lua record.lua ~/.config/hypr/hyprland.lua      one JSON object per shortcut, then one line {"done":true,"error":…}
-- Nothing of the config takes effect: no programs start, no files are written, no compositor is touched.
local entry = arg[1]
local dir = entry:match("^(.*)/[^/]*$") or "."
package.path = dir .. "/?.lua;" .. dir .. "/?/init.lua;" .. package.path

local real = { open = io.open, write = io.write, info = debug.getinfo }

-- ── No side effects ─────────────────────────────────────────────────────────
local function nothing() end
local silent = setmetatable({}, { __index = function(_, k)
    if k == "lines" then return function() return nothing end end
    if k == "read" then return function(_, how) return tostring(how):find("a") and "" or nil end end
    return function() return true end
end })
os.execute = function() return true, "exit", 0 end
os.remove, os.rename, os.exit = nothing, nothing, nothing
io.popen = function() return silent end
io.open = function(path, mode)
    if mode and mode:find("[wa+]") then return silent end
    return real.open(path, mode)
end
io.output = function() return silent end
io.write, print = nothing, nothing
package.loadlib = nil
debug.sethook(function() error("the config runs for too long without its compositor") end, "", 50000000)

-- ── The stand-in ────────────────────────────────────────────────────────────
-- Answers every field and every call. Lists are empty, or loops over them would never end.
local anything
local function same() return anything() end
anything = function()
    return setmetatable({}, {
        __index = function(t, k) if math.type(k) then return nil end; local v = anything(); rawset(t, k, v); return v end,
        __call = same, __len = function() return 0 end, __concat = function() return "" end, __tostring = function() return "" end,
        __add = function() return 0 end, __sub = function() return 0 end, __mul = function() return 0 end, __div = function() return 0 end,
        __mod = function() return 0 end, __idiv = function() return 0 end, __unm = function() return 0 end,
        __lt = function() return false end, __le = function() return false end,
    })
end
local function dispatcher(path)         -- hl.dsp.window.move({...}) -> { call = "window.move", args = {...} }
    return setmetatable({}, {
        __index = function(_, k) return dispatcher(path == "" and k or path .. "." .. k) end,
        __call = function(_, ...) return { call = path, args = { ... } } end,
    })
end

local binds, submap, ran = {}, "", nil
local function note(d) if ran and type(d) == "table" and rawget(d, "call") then ran[#ran + 1] = d end end
local handle = { __index = {
    set_enabled = function(b, on) b.rec.off = not on end, is_enabled = function(b) return not b.rec.off end,
    remove = function(b) b.rec.gone = true end, unbind = function(b) b.rec.gone = true end,
} }
local hl = setmetatable({ dsp = dispatcher("") }, { __index = function() return same end })
function hl.bind(keys, action, opts)
    local level, at = 2, nil                        -- the line in a config file, also when a helper does the binding
    repeat at = real.info(level, "Sl"); level = level + 1 until not at or at.what ~= "C"
    local rec = { keys = tostring(keys), action = action, opts = type(opts) == "table" and opts or {}, submap = submap,
                  file = at and at.source:gsub("^@", "") or "", line = at and at.currentline or 0 }
    binds[#binds + 1] = rec
    return setmetatable({ rec = rec }, handle)
end
function hl.define_submap(name, a, b)
    local fill, before = type(a) == "function" and a or b, submap
    submap = tostring(name)
    if type(fill) == "function" then pcall(fill) end
    submap = before
end
function hl.dispatch(d) note(d) return anything() end
function hl.exec_cmd(c) note({ call = "exec_cmd", args = { c } }) return anything() end
_G.hl = hl

-- ── Run it, then ask each function what it would do ─────────────────────────
local ok, err = pcall(dofile, entry)
for _, b in ipairs(binds) do
    if type(b.action) == "function" then
        ran = {}
        pcall(b.action)
        b.does, b.defined, ran = ran, real.info(b.action, "S").linedefined, nil
    else b.does = { b.action } end
end

-- ── JSON ────────────────────────────────────────────────────────────────────
local function str(s) return '"' .. s:gsub('[%c"\\\127-\255]', function(c)
    if c:byte() >= 128 then return c end
    return string.format("\\u%04x", c:byte()) end) .. '"' end
local function json(v, depth)
    local t = type(v)
    if t == "string" then return str(v) elseif t == "boolean" then return tostring(v)
    elseif t == "number" then return v == v and math.abs(v) < 1e300 and (math.type(v) == "integer" and tostring(v) or string.format("%.6g", v)) or "0"
    elseif t ~= "table" or depth > 6 or getmetatable(v) then return "null" end
    if #v > 0 then local o = {} for i, x in ipairs(v) do o[i] = json(x, depth + 1) end return "[" .. table.concat(o, ",") .. "]" end
    local o = {}
    for k, x in pairs(v) do if type(k) == "string" then o[#o + 1] = str(k) .. ":" .. json(x, depth + 1) end end
    table.sort(o)
    return "{" .. table.concat(o, ",") .. "}"
end
for _, b in ipairs(binds) do
    if not b.gone then
        real.write(json({ keys = b.keys, submap = b.submap, file = b.file, line = b.line, off = b.off or false, func = b.defined ~= nil,
            description = tostring(b.opts.description or b.opts.desc or ""), release = b.opts.release and true or false, does = b.does }, 0), "\n")
    end
end
real.write(json({ done = true, error = ok and "" or tostring(err) }, 0), "\n")
