nodes={}; callbacks={}
local methods={}
function methods:set(a) for k,v in pairs(a) do self[k]=v end end
function methods:clear_flag(f) self[f]=false end
function methods:add_flag(f) self[f]=true end
function methods:onevent(_,cb) tap=cb end
local function obj(_,o) return setmetatable(o,{__index=methods}) end
function methods:Image(o) nodes[#nodes+1]=obj(nil,o); return o end
function require(s)
  if s=='lvgl' then return {OPA=function(x) return x end,Object=obj,FLAG={HIDDEN='hidden',EVENT_BUBBLE='bubble',SCROLLABLE='scroll',CLICKABLE='click'},EVENT={ALL=1,CLICKED=2}} end
  return {subscribe=function(name,_,fn) callbacks[name]=fn end}
end
SCRIPT_PATH=''
function send(k,v) callbacks[k](nil,v*256) end
