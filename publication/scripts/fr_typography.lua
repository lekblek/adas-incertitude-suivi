-- Typographie française : espaces insécables avant ; : ? ! % » et unités, après «.
local NNBSP = "\u{202F}"
local NBSP = "\u{00A0}"

local function starts_with_any(s, list)
  for _, p in ipairs(list) do
    if s:sub(1, #p) == p then return p end
  end
  return nil
end

function Inlines(inlines)
  local out = pandoc.List()
  local i = 1
  while i <= #inlines do
    local cur = inlines[i]
    if cur.t == "Space" and i < #inlines and inlines[i + 1].t == "Str" then
      local nxt = inlines[i + 1].text
      local prev = (#out > 0) and out[#out] or nil
      if starts_with_any(nxt, { ";", "?", "!", "%" }) then
        out:insert(pandoc.Str(NNBSP))
      elseif starts_with_any(nxt, { ":", "»" }) then
        out:insert(pandoc.Str(NBSP))
      elseif prev and prev.t == "Str" and prev.text:sub(-1) == "«" then
        out:insert(pandoc.Str(NBSP))
      elseif prev and prev.t == "Str" and prev.text:match("^[%d,%.−+]+$")
          and (starts_with_any(nxt, { "px", "pp", "Hz", "ms", "s)", "s,", "s." }) or nxt == "s") then
        out:insert(pandoc.Str(NBSP))
      else
        out:insert(cur)
      end
    else
      out:insert(cur)
    end
    i = i + 1
  end
  return out
end
