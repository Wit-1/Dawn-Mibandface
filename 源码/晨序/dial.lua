local lv = require('lvgl')
local data = require('dataman')
local rows = {EVENTS}
local root = lv.Object(nil,{w=192,h=490,bg_color=0,bg_opa=lv.OPA(100),border_width=0,pad_all=0})
root:clear_flag(lv.FLAG.SCROLLABLE)
root:clear_flag(lv.FLAG.CLICKABLE)
root:add_flag(lv.FLAG.EVENT_BUBBLE)
local function image(file,x,y)
  local o = root:Image{src=(SCRIPT_PATH or '/')..file..'.png'}
  o:set{x=x,y=y}
  o:add_flag(lv.FLAG.EVENT_BUBBLE)
  o:clear_flag(lv.FLAG.CLICKABLE)
  return o
end
local function set(o,name)
  o:set{src=(SCRIPT_PATH or '/')..name..'.png'}
end
local function show(o,on)
  if on then o:clear_flag(lv.FLAG.HIDDEN) else o:add_flag(lv.FLAG.HIDDEN) end
end
local function number(prefix,n,cx,y,width)
  local group={}
  for i=1,n do group[i]=image(prefix..'0',0,y) end
  local last
  return function(s)
    if s==last then return end
    last=s
    for i,o in ipairs(group) do
      if i<=#s then
        set(o,prefix..s:sub(i,i))
        o:set{x=math.floor(cx+(i-1-#s/2)*width)}
      end
      show(o,i<=#s)
    end
  end
end
local function two(v) return string.format('%02d',v) end
image('base',0,0)
local arc=image('b0',29,10)
local battery=number('p',3,89,25,9)
local pct=image('pct',99,25)
local month=number('d',2,54,52,10)
local day=number('d',2,94,52,10)
local week=image('w0',112,51)
local hour=number('h',2,96,82,62)
local minute=number('m',2,96,163,62)
local pulse=number('s',3,64,255,12)
local weather=image('temp',104,254)
local temp=number('s',3,149,255,12)
local degree=image('degree',162,256)
image('plate',4,299)
local course=image('c0',4,299)
local status=image('t6',74,303)
local whenM=number('f',2,28,305,9)
local whenD=number('f',2,56,305,9)
local slash=image('slash',39,305)
local steps=number('s',6,49,424,12)
local sleepHours=number('s',2,127,424,12)
local sleepMinutes=number('s',2,157,424,12)
local function sleep(_,v)
  -- Keep fractional hours until after conversion from the band's fixed-point value.
  local total=type(v)=='number' and v>0 and v<=24*256 and math.floor((v*60+128)/256) or 0
  sleepHours(total>0 and two(total//60) or '--')
  sleepMinutes(total>0 and two(total%60) or '--')
end
local year,mo,dd,h,m,manual
local condition
local function sky()
  local v=condition
  local icon='temp'
  if v==0 then icon=(h and (h<6 or h>=19)) and 'night' or 'sun'
  elseif v==1 then icon='cloud'
  elseif v==2 then icon='over'
  elseif v==4 or v==5 then icon='storm'
  elseif v==3 or v==19 or v==301 or (v>=7 and v<=12) or (v>=21 and v<=25) then icon='rain'
  elseif v==6 or v==33 or (v>=13 and v<=17) or (v>=26 and v<=28) then icon='snow'
  elseif v==18 or v==20 or v==49 or (v>=29 and v<=32) or (v>=53 and v<=58) then icon='mist' end
  set(weather,icon)
end
local selected=0
local function refresh()
  if not (year and mo and dd and h and m) then return end
  local today=year*10000+mo*100+dd
  local clock=h*100+m
  local k=manual
  if not k then
    k=1
    while rows[k] and (rows[k][1]<today or (rows[k][1]==today and rows[k][3]<=clock)) do k=k+1 end
  end
  local r=rows[k]
  selected=r and k or 0
  show(slash,r~=nil)
  if not r then
    whenM(''); whenD(''); set(course,'c0'); set(status,'t5')
    return
  end
  whenM(two(r[1]//100%100)); whenD(two(r[1]%100))
  local active=r[1]==today and clock>=r[2] and clock<r[3]
  local exam=r[4]
  local ended=r[1]<today or (r[1]==today and clock>=r[3])
  local tag=ended and 7 or active and (exam and 2 or 1) or (manual and 4 or (exam and 3 or 0))
  set(status,'t'..tag)
  set(course,'c'..r[5])
end
course:add_flag(lv.FLAG.CLICKABLE)
course:onevent(lv.EVENT.ALL,function(_,code)
  if code==lv.EVENT.CLICKED then
    manual=selected%#rows+1
    refresh()
  end
end)
local function redraw()
  if h then hour(two(h)) end
  if condition then sky() end
  if m then minute(two(m)) end
  if mo then month(two(mo)) end
  if dd then day(two(dd)) end
  manual=nil
  refresh()
end
local function sub(name,fn,signed)
  pcall(data.subscribe,name,root,function(_,v)
    if type(v)=='number' and (signed or v>=0) then fn(math.floor(v/256)) end
  end)
end
battery('--'); steps('--'); sleep(); pulse('--'); temp('--')
local ok,t=pcall(function() return os.date('*t') end)
if ok and t then
  year,mo,dd,h,m=t.year,t.month,t.day,t.hour,t.min
  set(week,'w'..(t.wday-1))
  redraw()
end
sub('dateYear',function(v)
  if v>=20 and v<=99 then v=v+2000 end
  if v>=2000 and v<2200 and year~=v then year=v; redraw() end
end)
sub('dateMonth',function(v) if v>0 and v<=12 and mo~=v then mo=v; redraw() end end)
sub('dateDay',function(v) if v>0 and v<=31 and dd~=v then dd=v; redraw() end end)
sub('dateWeek',function(v) set(week,'w'..(v%7)) end)
sub('timeHour',function(v) if v<24 and h~=v then h=v; redraw() end end)
sub('timeMinute',function(v) if v<60 and m~=v then m=v; redraw() end end)
sub('systemStatusBattery',function(v)
  if v<=100 then
    battery(tostring(v))
    pct:set{x=90+(#tostring(v)*9)//2}
    set(arc,'b'..((v+2)//5*5))
  end
end)
sub('healthStepCount',function(v) if v<1000000 then steps(tostring(v)) end end)
pcall(data.subscribe,'healthSleepDuration',root,sleep)
sub('healthHeartRate',function(v) pulse(v>0 and v<255 and tostring(v) or '--') end)
sub('weatherCurrentWeather',function(v) condition=v; sky() end)
sub('weatherCurrentTemperature',function(v)
  local s=v>=-80 and v<=65 and tostring(v) or '--'
  temp(s)
  degree:set{x=150+#s*6}
end,true)
pageOnResume=redraw
