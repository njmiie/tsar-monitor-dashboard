/* ===== 服务器监控可视化大屏 —— ECharts + 实时刷新 ===== */
const C = ['#00d4ff','#7c5cff','#ff6b6b','#4ecca3','#ffd93d','#ff8c42','#e056fd','#48dbfb'];
const charts = {};
let rtRunning = true;     // 是否自动刷新
let rtSpeed = 5000;       // 刷新间隔(ms)
let rtTimer = null;       // 定时器
let progTimer = null;     // 进度条动画
let rtRound = 0;          // 刷新轮次

// 通用ECharts暗色配置
function baseOpt(){
  return { textStyle:{color:'#a0aec0',fontFamily:'Microsoft YaHei'},
           grid:{left:'8%',right:'5%',bottom:'12%',top:'15%'},
           legend:{textStyle:{color:'#a0aec0'},top:5},
           tooltip:{trigger:'axis',backgroundColor:'rgba(17,26,53,.95)',borderColor:'#1e2d5a',textStyle:{color:'#e0e6ff'}} };
}
function initChart(id){
  const el = document.getElementById(id);
  if(!el) return null;
  if(charts[id]) return charts[id];
  const c = echarts.init(el, null, {renderer:'canvas'});
  charts[id] = c;
  return c;
}

// ---- 时钟 ----
function p(n){return n<10?'0'+n:n}
function tick(){
  const d = new Date();
  document.getElementById('clock').textContent =
    d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds());
}
setInterval(tick,1000); tick();

// ---- KPI 数字动画 ----
function animateNum(el, target, suffix=''){
  const cur = parseFloat((el.textContent||'0').replace(/[^\d.-]/g,'')) || 0;
  const tgt = parseFloat(target) || 0;
  const steps = 20;
  const delta = (tgt - cur) / steps;
  let i = 0;
  clearInterval(el._anim);
  el._anim = setInterval(()=>{
    i++;
    const v = cur + delta * i;
    el.textContent = (i >= steps ? tgt : v).toFixed(target % 1 === 0 ? 0 : 1) + suffix;
    if(i >= steps) clearInterval(el._anim);
  }, 25);
}

// ---- 渲染所有图表(用realtime数据) ----
function renderAll(d){
  const k = d.kpi;
  // KPI 动画
  animateNum(document.getElementById('kpi-host'), k.host_count);
  animateNum(document.getElementById('kpi-mod'), k.mod_count);
  document.getElementById('kpi-record').textContent = (k.record_count/10000).toFixed(1)+'万';
  animateNum(document.getElementById('kpi-cpu'), k.avg_cpu, '%');
  animateNum(document.getElementById('kpi-mem'), k.avg_mem, 'MB');

  // ---- CPU 趋势 ----
  const c1 = initChart('chart-cpu');
  if(c1){
    const o = baseOpt();
    o.legend.data = ['平均CPU','峰值CPU'];
    o.xAxis = {type:'category',data:d.cpu_trend.hours,axisLabel:{color:'#6b7a9f',fontSize:10,rotate:45,maxPostInterval:3}};
    o.yAxis = {type:'value',name:'%',axisLabel:{color:'#6b7a9f'},splitLine:{lineStyle:{color:'rgba(30,45,90,.3)'}}};
    o.series = [
      {name:'平均CPU',type:'line',smooth:true,data:d.cpu_trend.avg,symbol:'none',lineStyle:{width:2,color:C[0]},
       areaStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'rgba(0,212,255,.3)'},{offset:1,color:'rgba(0,212,255,0)'}])}},
      {name:'峰值CPU',type:'line',smooth:true,data:d.cpu_trend.max,symbol:'none',lineStyle:{width:1.5,color:C[2],type:'dashed'}}
    ];
    o.tooltip.formatter = p => '时间: '+p[0].axisValue+'<br/>'+p.map(x=>x.marker+x.seriesName+': '+x.value+'%').join('<br/>');
    c1.setOption(o, true);
  }

  // ---- 各主机CPU ----
  const c2 = initChart('chart-hostcpu');
  if(c2){
    const o = baseOpt();
    o.grid.bottom = '20%';
    o.xAxis = {type:'category',data:d.host_cpu.hosts,axisLabel:{color:'#6b7a9f',rotate:45,fontSize:10}};
    o.yAxis = {type:'value',name:'%',axisLabel:{color:'#6b7a9f'},splitLine:{lineStyle:{color:'rgba(30,45,90,.3)'}}};
    o.tooltip = {trigger:'axis',backgroundColor:'rgba(17,26,53,.95)',borderColor:'#1e2d5a',textStyle:{color:'#e0e6ff'},
                 formatter:p=>{const i=p[0].dataIndex;return d.host_cpu.hosts[i]+' ('+d.host_cpu.owners[i]+')<br/>CPU: '+p[0].value+'%';}};
    o.series = [{type:'bar',data:d.host_cpu.values.map((v,i)=>({value:v,itemStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:C[i%C.length]},{offset:1,color:C[i%C.length]+'33'}])}})),
                 barWidth:'60%',itemStyle:{borderRadius:[4,4,0,0]}}];
    c2.setOption(o, true);
  }

  // ---- 指标分布饼图 ----
  const c3 = initChart('chart-dist');
  if(c3){
    c3.setOption({tooltip:{trigger:'item',backgroundColor:'rgba(17,26,53,.95)',borderColor:'#1e2d5a',textStyle:{color:'#e0e6ff'}},
      legend:{bottom:5,textStyle:{color:'#a0aec0'}},
      series:[{type:'pie',radius:['40%','70%'],center:['50%','45%'],data:d.metric_dist,
        label:{color:'#a0aec0',formatter:'{b}\n{d}%'},
        itemStyle:{borderColor:'#111a35',borderWidth:2},
        color:[C[0],C[1]]}]}, true);
  }

  // ---- 内存仪表盘 ----
  const c4 = initChart('chart-mem');
  if(c4){
    c4.setOption({
      series:[{
        type:'gauge',radius:'85%',center:['50%','55%'],min:0,max:100,
        axisLine:{lineStyle:{width:12,color:[[0.3,'#4ecca3'],[0.7,'#ffd93d'],[1,'#ff6b6b']]}},
        pointer:{itemStyle:{color:'#00d4ff'},length:'65%',width:4},
        axisTick:{distance:-12,length:5,lineStyle:{color:'#fff',width:1}},
        splitLine:{distance:-12,length:12,lineStyle:{color:'#fff',width:2}},
        axisLabel:{color:'#6b7a9f',distance:-22,fontSize:10},
        detail:{valueAnimation:true,formatter:'{value}%',color:'#00d4ff',fontSize:22,offsetCenter:[0,'30%']},
        title:{color:'#a0aec0',offsetCenter:[0,'55%'],fontSize:12},
        data:[{value:d.memory.used_pct,name:'内存使用率'}]
      }]
    }, true);
  }

  // ---- 磁盘使用率 ----
  const c5 = initChart('chart-disk');
  if(c5){
    const o = baseOpt();
    o.grid.bottom = '22%';
    o.xAxis = {type:'category',data:d.disk_util.labels,axisLabel:{color:'#6b7a9f',rotate:45,fontSize:9}};
    o.yAxis = {type:'value',name:'%',axisLabel:{color:'#6b7a9f'},splitLine:{lineStyle:{color:'rgba(30,45,90,.3)'}}};
    o.series = [{type:'bar',data:d.disk_util.values.map((v,i)=>({value:v,itemStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:C[(i+2)%C.length]},{offset:1,color:C[(i+2)%C.length]+'33'}])}})),
                 barWidth:'50%',itemStyle:{borderRadius:[4,4,0,0]}}];
    o.tooltip = {trigger:'axis',backgroundColor:'rgba(17,26,53,.95)',borderColor:'#1e2d5a',textStyle:{color:'#e0e6ff'}};
    c5.setOption(o, true);
  }

  // ---- 网络带宽 ----
  const c6 = initChart('chart-net');
  if(c6){
    const o = baseOpt();
    o.legend.data = ['入站(MB/s)','出站(MB/s)'];
    o.xAxis = {type:'category',data:d.network.hours,axisLabel:{color:'#6b7a9f',fontSize:10,rotate:45,maxPostInterval:3}};
    o.yAxis = {type:'value',name:'MB/s',axisLabel:{color:'#6b7a9f'},splitLine:{lineStyle:{color:'rgba(30,45,90,.3)'}}};
    o.series = [
      {name:'入站(MB/s)',type:'line',smooth:true,data:d.network.net_in,symbol:'none',lineStyle:{width:2,color:C[0]},
       areaStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'rgba(0,212,255,.25)'},{offset:1,color:'rgba(0,212,255,0)'}])}},
      {name:'出站(MB/s)',type:'line',smooth:true,data:d.network.net_out,symbol:'none',lineStyle:{width:2,color:C[3]},
       areaStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'rgba(78,204,163,.25)'},{offset:1,color:'rgba(78,204,163,0)'}])}}
    ];
    c6.setOption(o, true);
  }

  // ---- 负载趋势 ----
  const c7 = initChart('chart-load');
  if(c7){
    const o = baseOpt();
    o.legend.data = ['1分钟','5分钟','15分钟'];
    o.xAxis = {type:'category',data:d.load.hours,axisLabel:{color:'#6b7a9f',fontSize:9,rotate:45,maxPostInterval:3}};
    o.yAxis = {type:'value',axisLabel:{color:'#6b7a9f'},splitLine:{lineStyle:{color:'rgba(30,45,90,.3)'}}};
    o.series = [
      {name:'1分钟',type:'line',smooth:true,data:d.load.load1,symbol:'none',lineStyle:{width:2,color:C[0]}},
      {name:'5分钟',type:'line',smooth:true,data:d.load.load5,symbol:'none',lineStyle:{width:2,color:C[1]}},
      {name:'15分钟',type:'line',smooth:true,data:d.load.load15,symbol:'none',lineStyle:{width:2,color:C[3]}},
    ];
    c7.setOption(o, true);
  }

  // ---- Top5雷达 ----
  const c8 = initChart('chart-radar');
  if(c8){
    c8.setOption({
      tooltip:{backgroundColor:'rgba(17,26,53,.95)',borderColor:'#1e2d5a',textStyle:{color:'#e0e6ff'}},
      legend:{bottom:0,textStyle:{color:'#a0aec0',fontSize:10}},
      radar:{
        indicator:[{name:'CPU',max:100},{name:'内存',max:70000},{name:'网络',max:300},{name:'负载',max:10}],
        axisName:{color:'#a0aec0',fontSize:11},
        splitLine:{lineStyle:{color:'rgba(30,45,90,.5)'}},
        splitArea:{areaStyle:{color:['rgba(0,212,255,.03)','rgba(0,212,255,.06)']}},
        axisLine:{lineStyle:{color:'rgba(30,45,90,.5)'}}
      },
      series:[{type:'radar',data:d.top_hosts.hosts.map((h,i)=>({
        value:[d.top_hosts.cpu[i],d.top_hosts.mem[i],d.top_hosts.net[i],d.top_hosts.load[i]],
        name:h,lineStyle:{color:C[i%C.length]},areaStyle:{color:C[i%C.length]+'22'},symbolSize:4
      })),emphasis:{lineStyle:{width:3}}}]
    }, true);
  }

  // ---- 主机状态表 ----
  const tb = document.querySelector('#host-table tbody');
  if(tb){
    tb.innerHTML = d.host_status.map(r=>{
      let badge = 'badge-ok', st = '正常';
      const cpu = parseFloat(r.cpu)||0;
      if(cpu > 70){badge='badge-danger';st='高负载';}
      else if(cpu > 50){badge='badge-warn';st='中等';}
      return `<tr><td>${r.hostid}</td><td>${r.owner||'-'}</td><td>${r.model||'-'}</td><td>${r.location1||'-'}</td>`+
             `<td>${r.cpu??'-'}</td><td>${r.mem??'-'}</td><td>${r.net??'-'}</td><td>${r.load1??'-'}</td>`+
             `<td><span class="badge ${badge}">${st}</span></td></tr>`;
    }).join('');
  }

  // 更新状态栏
  rtRound++;
  document.getElementById('rt-info').textContent =
    `当前时段: ${d.current_hour} · 第 ${rtRound} 轮 · tick=${d.tick}`;
}

// ---- 进度条动画 ----
function startProgress(){
  const bar = document.getElementById('rt-progress');
  if(!bar) return;
  clearInterval(progTimer);
  let pct = 0;
  const step = 100 / (rtSpeed / 50);
  bar.style.width = '0%';
  progTimer = setInterval(()=>{
    pct += step;
    if(pct >= 100){ clearInterval(progTimer); }
    else { bar.style.width = pct + '%'; }
  }, 50);
}

// ---- 主刷新函数 ----
function refresh(){
  fetch('/api/realtime?window=24')
    .then(r=>r.json())
    .then(d=>{
      renderAll(d);
      if(rtRunning) startProgress();
    })
    .catch(e=>console.error('refresh error:',e));
}

// ---- 控制: 暂停/恢复 ----
function toggleRT(){
  rtRunning = !rtRunning;
  const dot = document.getElementById('live-dot');
  const label = document.getElementById('live-label');
  const btn = document.getElementById('btn-toggle');
  if(rtRunning){
    dot.classList.remove('paused');
    label.classList.remove('paused');
    label.textContent = 'LIVE';
    btn.textContent = '暂停';
    scheduleNext();
    startProgress();
  } else {
    dot.classList.add('paused');
    label.classList.add('paused');
    label.textContent = 'PAUSED';
    btn.textContent = '恢复';
    clearTimeout(rtTimer);
    clearInterval(progTimer);
    document.getElementById('rt-progress').style.width = '0%';
  }
}

// ---- 控制: 切换速度 ----
function toggleSpeed(){
  const speeds = [5000, 3000, 1000];
  const labels = ['5s/次', '3s/次', '1s/次'];
  const btn = document.getElementById('btn-speed');
  let idx = speeds.indexOf(rtSpeed);
  idx = (idx + 1) % speeds.length;
  rtSpeed = speeds[idx];
  btn.textContent = labels[idx];
  btn.dataset.speed = rtSpeed;
  if(rtRunning){
    scheduleNext();
    startProgress();
  }
}

// ---- 调度下次刷新 ----
function scheduleNext(){
  clearTimeout(rtTimer);
  rtTimer = setTimeout(()=>{
    refresh();
    scheduleNext();
  }, rtSpeed);
}

// ---- 绑定按钮 ----
document.getElementById('btn-toggle').addEventListener('click', toggleRT);
document.getElementById('btn-speed').addEventListener('click', toggleSpeed);

// ---- 启动 ----
refresh();
scheduleNext();
startProgress();

// ---- 窗口resize ----
window.addEventListener('resize', ()=>{
  Object.values(charts).forEach(c => c && c.resize());
});
setTimeout(()=>Object.values(charts).forEach(c=>c&&c.resize()), 500);
