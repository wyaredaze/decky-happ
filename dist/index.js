const bridge = window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit;
let api;
try { api = bridge.connect(2, "Happ"); }
catch { api = bridge.connect(1, "Happ"); }
const rpc = api.callable("command");
const h = SP_REACT.createElement;
const {useEffect, useRef, useState} = SP_REACT;
const {PanelSection, PanelSectionRow, ButtonItem, TextField, Focusable, DialogButton} = DFL;
// These controls change only React state and can stay usable during a Happ RPC.
const localControls = new Set(["lang-steam","lang-ru","lang-en","servers","options","order","more"]);

function ordered(rows, mode, search, language) {
  const byName=(a,b)=>a.name.localeCompare(b.name,language,{numeric:true});
  return rows.filter(r => r.name.toLocaleLowerCase().includes(search.trim().toLocaleLowerCase()))
    .sort((a,b) => mode === "name" ? byName(a,b)
      : (a.ms ?? Infinity) - (b.ms ?? Infinity) || Number(a.ms==null && !!a.tested)-Number(b.ms==null && !!b.tested) || byName(a,b));
}

function initialLanguageMode() {
  try {
    const saved=window.localStorage.getItem("happ-deck.language");
    if(saved==="en" || saved==="ru") return saved;
  } catch {}
  return "steam";
}

function steamLanguage() {
  const locale=globalThis.document?.documentElement?.lang || globalThis.navigator?.language || "en";
  return /^(?:ru(?:-|$)|russian$)/i.test(locale)?"ru":"en";
}

const englishLabels = {
  "Серверы": "Servers",
  "Подписки": "Subscriptions",
  "Подписка ": "Subscription ",
  "Установка Happ": "Install Happ",
  "Для подключения нужен Happ. Плагин загрузит официальный пакет 4.7.2 и установит его системную службу.": "Happ is required to connect. Download the official 4.7.2 package and install its system service.",
  "Установить Happ · 85 МБ": "Install Happ · 85 MB",
  "Подключение": "Connection",
  "Проверяю наличие Happ…": "Checking for Happ…",
  "Ссылка подписки": "Subscription URL",
  "Добавляю…": "Adding…",
  "Добавить подписку": "Add subscription",
  "Загрузить сохранённые серверы": "Load saved servers",
  "Подписка по умолчанию": "Default subscription",
  "Загрузить список с переподключением": "Reconnect and load servers",
  "Загрузить список серверов": "Load servers",
  "Обновить с переподключением": "Reconnect and refresh",
  "Обновить подписку": "Refresh subscription",
  "Нет ответа": "No response",
  "нет ответа.": "no response",
  "Получение состояния…": "Reading status…",
  "● Подключено": "● Connected",
  "○ Отключено": "○ Disconnected",
  "Текущий сервер": "Current server",
  "Выберите сервер подписки по умолчанию.": "Choose a server from your default subscription.",
  "Отключить": "Disconnect",
  "Подключить": "Connect",
  "Проверяю…": "Testing…",
  "Проверить пинг": "Test ping",
  "Найти сервер": "Find a server",
  "Пинг с переподкл.": "Reconnect & test",
  "Пинг всех": "Ping all",
  "По пингу ↑": "Latency ↑",
  "По имени А–Я": "Name A–Z",
  "Для чтения списка Happ кратко переподключится.": "Happ will briefly reconnect to load the server list.",
  "Проверка пинга загрузит актуальный список.": "Ping all to load the current server list.",
  "Выбор другого сервера переподключит Happ.": "Choosing another server will reconnect Happ.",
  "Ожидает": "Pending",
  "По этому запросу серверов нет.": "No matching servers.",
  "Показать ещё · осталось ": "Show more · remaining: ",
  " мс": " ms",
  "Нет ответа от Happ. Пробую подключиться снова.": "Happ is not responding. Retrying…",
  "Подписка выбрана. Выберите сервер из её списка.": "Subscription selected. Choose one of its servers.",
  "Действие не подтверждено. Проверьте состояние соединения.": "Action not confirmed. Check the connection status.",
  "Нет связи с экраном Steam Deck.": "Could not reach the Steam Deck display.",
  "Не удалось определить положение окна Happ.": "Could not locate the Happ window.",
  "Happ не принял нажатие.": "Happ did not accept the input.",
  "Управление списком проверено на Happ 4.7.2. Версия окна изменилась.": "Server list controls require Happ 4.7.2. The window version has changed.",
  "Не удалось открыть окно Happ в игровом режиме.": "Could not open Happ in Gaming Mode.",
  "Откройте раздел Servers в Happ.": "Open Servers in Happ.",
  "Откройте Servers в Happ при стандартном масштабе.": "Open Servers in Happ at default zoom.",
  "Размер окна изменился. Откройте список ещё раз.": "The window was resized. Reopen the server list.",
  "Не удалось развернуть все подписки в окне Happ.": "Could not expand all subscriptions in Happ.",
  "Не удалось однозначно определить подписку выбранного сервера.": "Could not identify a unique subscription for this server.",
  "Happ не показал выбранный сервер. Разверните подписку в списке Happ.": "The selected server is hidden. Expand its subscription in Happ.",
  "Happ изменил список. Проверьте выбранный сервер перед подключением.": "The list changed. Check the selected server before connecting.",
  "Для чтения обновлённого списка один раз отключите Happ. Последующие замеры работают при подключённом Happ.": "Disconnect once to read the updated list. Further ping tests can run while connected.",
  "В подписке нет доступных серверов. Проверьте ссылку подписки.": "This subscription has no available servers. Check its URL.",
  "Happ ещё загружает серверы. Повторите загрузку списка.": "Happ is still loading servers. Try loading the list again.",
  "Happ подключился во время чтения списка. Повторите после отключения.": "Happ connected while reading the list. Retry after disconnecting.",
  "Happ не показал серверов. Откройте подписку и повторите.": "Happ returned no servers. Open the subscription and retry.",
  "Подписка изменилась во время чтения. Повторите проверку.": "The subscription changed while reading. Retry the check.",
  "Кнопка проверки пинга в Happ недоступна.": "Happ’s ping control is unavailable.",
  "Не удалось прочитать результаты проверки Happ.": "Could not read Happ’s ping results.",
  "Читаю серверы подписки…": "Reading subscription servers…",
  "Для чтения нового списка нужна короткая пауза соединения. Выберите проверку с переподключением.": "Reading the new list requires a short interruption. Choose the reconnect option.",
  "Проверьте сервер Happ перед повторным подключением.": "Check the selected server before reconnecting.",
  "В подключении по умолчанию нет серверов.": "The default subscription has no servers.",
  "Подписка обновилась во время замера. Запустите проверку ещё раз.": "The subscription changed during the test. Start a new test.",
  "Список изменился. Нажмите «Проверить все серверы».": "The list changed. Select Ping all.",
  "Сервер исчез из списка.": "This server is no longer in the list.",
  "Перед сменой сервера отключите Happ.": "Disconnect before changing servers.",
  "Сервер переместился. Обновите список подписки.": "The server moved. Refresh the subscription list.",
  "Happ не подтвердил изменение состояния соединения.": "Happ did not confirm the connection change.",
  "Подписка изменилась. Отключите Happ и перечитайте список серверов.": "The subscription changed. Disconnect and reload the list.",
  "Переключение не удалось. Проверьте выбранный сервер и состояние Happ.": "Switch failed. Check the server and Happ connection.",
  "Переключение не удалось. Восстановлено предыдущее подключение.": "Switch failed. The previous connection was restored.",
  "Сначала установите Happ.": "Install Happ first.",
  "Проверьте ссылку подписки.": "Check the subscription URL.",
  "Вставьте HTTPS-ссылку подписки или ссылку Happ.": "Enter an HTTPS subscription URL or a Happ link.",
  "Подписка добавлена.": "Subscription added.",
  "Happ ещё не подтвердил импорт. Проверьте ссылку и доступность подписки.": "Happ has not confirmed the import. Check the URL and provider availability.",
  "Подключение отсутствует в списке.": "Subscription not found.",
  "Список подписок обновлён.": "Subscription list updated.",
  "Выберите сервер подключения по умолчанию или назначьте текущее подключение.": "Choose a server from the default subscription, or change the default.",
  "Сначала выберите сервер Happ.": "Select a Happ server first.",
  "Пинг Happ: нет ответа.": "Happ ping: no response.",
  "Список изменился. Обновите список и выберите сервер ещё раз.": "The list changed. Refresh and select the server again.",
  "Отключите Happ перед сменой сервера.": "Disconnect Happ before changing servers.",
  "Happ обновил подписку.": "Happ refreshed the subscription.",
  "Обновление запрошено. Happ не подтвердил сохранение подписки.": "Refresh requested. Happ did not confirm saving the subscription.",
  "Неизвестная команда.": "Unknown command.",
  "Окно Happ не ответило вовремя. Повторите действие.": "The Happ window timed out. Try again.",
  "Не удалось прочитать настройки Happ. Откройте приложение и проверьте подписку.": "Could not read Happ settings. Check your subscription in the app.",
  "На Deck отсутствует Happ или одна из программ для управления его окном.": "Happ or a required window-control utility is missing.",
  "Не удалось выполнить действие. Проверьте Happ и его окно Servers.": "Action failed. Check Happ and its Servers window.",
  "Для установки службы Happ переустановите пакет плагина с разрешением root в Decky.": "Reinstall the plugin with its Decky root permission to install the Happ service.",
  "Обнаружена незавершённая установка Happ. Проверьте /opt/happ и службу happd в режиме рабочего стола.": "Incomplete Happ installation found. Check /opt/happ and happd in Desktop Mode.",
  "Загружаю Happ 4.7.2 · 85 МБ…": "Downloading Happ 4.7.2 · 85 MB…",
  "Проверяю и распаковываю пакет…": "Verifying and extracting the package…",
  "Контрольная сумма пакета не совпала. Повторите загрузку.": "Package checksum mismatch. Download again.",
  "В пакете отсутствуют файлы Happ.": "Required Happ files are missing from the package.",
  "Запускаю службу Happ…": "Starting the Happ service…",
  "Модуль Happ завершился без ответа.": "The Happ worker exited without a response.",
  "Happ не ответил вовремя. Проверьте его состояние перед повторной попыткой.": "Happ timed out. Check its status before retrying.",
  "Happ установлен.": "Happ installed.",
  "Happ установлен. Добавьте подписку в панели Decky.": "Happ installed. Add a subscription in Decky.",
  "Не удалось скачать пакет Happ. Проверьте интернет и повторите.": "Could not download Happ. Check your connection and retry.",
  "Не удалось распаковать Happ или запустить его службу.": "Could not extract Happ or start its service.",
  "Установка прервана. Проверьте свободное место и доступ к /opt.": "Installation interrupted. Check disk space and access to /opt.",
  "Не удалось запустить проверку серверов.": "Could not start the server check.",
  "Начинаю установку…": "Starting installation…",
  "Читаю список…": "Reading the list…",
  "Happ ещё читает список подписки. Выбор станет доступен при начале замера.": "Happ is reading the subscription. Server selection returns when ping begins.",
  "Дождитесь окончания замера перед изменением списка серверов.": "Wait for the ping test to finish before editing the list.",
  "Результат выбранного сервера появится в текущей проверке.": "The current test will report this server’s result."
};

function translate(language,value) {
  if(language!=="en" || typeof value!=="string") return value;
  if(Object.hasOwn(englishLabels,value)) return englishLabels[value];
  return value.replace(/^Ответили (\d+) из (\d+)$/,"$1 of $2 responded")
    .replace(/^Пинг Happ · (\d+) из (\d+)$/,"Happ ping · $1 of $2")
    .replace(/^Пинг Happ: (\d+) мс$/,"Happ ping: $1 ms")
    .replace(/^Прочитано серверов · (\d+)$/,"Servers read · $1")
    .replace(/^Happ передал (\d+) из (\d+) результатов\. Повторите проверку пинга\.$/,"Happ returned $1 of $2 results. Retry the ping test.");
}

let lastPanelView=null;
function Panel({languageMode,changeLanguage,enabled=true}) {
  const [view,setView] = useState(lastPanelView);
  function setData(next) { lastPanelView=next;setView(next); }
  const offlineLayout={rows:[],name:"—"};
  const data=enabled?view:{...(view||offlineLayout),connected:false};
  const language=languageMode==="steam"?steamLanguage():languageMode;
  const t=value=>translate(language,value);
  const [job,setJob] = useState("");
  const [live,setLive] = useState(null);
  const [busy,setBusy] = useState("");
  const [pingResult,setPingResult] = useState(null);
  const [notice,setNotice] = useState("");
  const [url,setUrl] = useState("");
  const [search,setSearch] = useState("");
  const [mode,setMode] = useState("ping");
  const [limit,setLimit] = useState(6);
  const [settings,setSettings] = useState(false);
  const alive = useRef(false);
  const locked = useRef(false);
  const measuring = useRef(false);
  const seq = useRef(0);
  useEffect(() => {
    if(!enabled) {
      locked.current=false;measuring.current=false;
      setBusy("");setJob("");setLive(null);setNotice("");
      return;
    }
    alive.current = true;
    let pending=false, last=0;
    async function sync() {
      if (pending || (locked.current && !measuring.current)) return;
      pending=true;
      const revision=seq.current;
      const valid=()=>alive.current && revision===seq.current;
      try {
        const state=await rpc("poll",{quiet:!measuring.current});
        if (!valid()) return;
        if (state.running) {
          measuring.current=true;
          setJob(state.progress);
          setLive(state.phase==="ping"?{sub:state.sub,samples:state.samples||{}}:null);
        } else if (measuring.current && !locked.current) {
          measuring.current=false;
          setJob("");
          setLive(null);
          if (state.result?.rows) setData(state.result);
          if (state.result?.error) setNotice(state.result.error);
          else if (state.result?.message) setNotice(state.result.message);
          else if (state.result?.rows) {
            const n=state.result.rows.filter(r=>r.ms!=null).length;
            setNotice("Ответили "+n+" из "+state.result.rows.length);
          }
          last=0;
        }
        if (locked.current) return;
        if (((!state.running || state.phase==="ping") && Date.now()-last>2200) || last===0) {
          const view=await rpc("list",{});
          if (!valid()) return;
          if (view.error) setNotice(view.error);
          else setData(view);
          last=Date.now();
        }
      } catch {
        if(valid()) setNotice("Нет ответа от Happ. Пробую подключиться снова.");
      } finally {pending=false;}
    }
    sync();
    const timer=setInterval(sync,500);
    return ()=>{alive.current=false;++seq.current;clearInterval(timer);};
  },[enabled]);

  async function act(action,args={}) {
    if (!enabled || locked.current) return;
    locked.current=true;
    const revision=++seq.current;
    const current=()=>alive.current && revision===seq.current;
    setBusy(action);
    setNotice("");
    try {
      const result=await rpc(action,args);
      if(!current()) return;
      if(result.error) {
        if(action==="ping") setPingResult({id:data.id,error:result.error});
        else setNotice(result.error);
        return;
      }
      if(result.running) {
        measuring.current=true;
        if(action==="all"){ setMode("ping");setLimit(6);setPingResult(null); }
        setJob(result.progress);
        setLive(result.phase==="ping"?{sub:result.sub,samples:result.samples||{}}:null);
        return;
      }
      if(action==="ping") {
        setPingResult({id:data.id,message:result.message,time:Date.now()});
        if(result.sample && result.sample.id===data.id) {
          setData({...data,rows:(data.rows||[]).map(row=>row.id===result.sample.id?{...row,...result.sample}:row)});
        }
        // Polling refreshes the list independently. Release the controls with the ping result.
        return;
      }
      else if(result.message) setNotice(result.message);
      if(action==="add" || action==="refresh") {
        if(action==="add") setUrl("");
        if((result.rescan || action==="refresh") && !measuring.current) {
          const scan=await rpc("scan",{reconnect:!!args.reconnect});
          if(!current()) return;
          if(scan.running) { measuring.current=true;setJob(scan.progress); }
          else if(scan.error) setNotice(scan.error);
        }
      }
      if(action==="default" || action==="pin") {
        setSettings(false); setSearch(""); setLimit(6);
        setNotice("Подписка выбрана. Выберите сервер из её списка.");
      }
      const view=result.rows ? result : await rpc("list",{});
      if(current()) {
        if(view.error) setNotice(view.error);
        else setData(view);
      }
    } catch {
      if(current()) setNotice("Действие не подтверждено. Проверьте состояние соединения.");
    } finally {if(current()){locked.current=false;setBusy("");}}
  }

  const disabledControl=(key,disabled)=>!enabled || !!disabled || (!!busy && !localControls.has(key));
  const preparing=!!job && !live;
  const row=(key,child)=>h(PanelSectionRow,{key},child);
  const btn=(key,title,fn,disabled=false)=>row(key,h(ButtonItem,{layout:"below",disabled:disabledControl(key,disabled),onClick:disabledControl(key,disabled)?undefined:fn},title));
  const text=(key,value)=>row(key,h("div",{style:{fontSize:13,padding:"4px 0",overflowWrap:"anywhere"}},value));
  const baseRows=data?.rows || [];
  const measuringHere=live && live.sub===data?.default;
  const rows=measuringHere ? baseRows.map(r=>({...r,ms:null,tested:null,...live.samples[r.id]})) : baseRows;
  const filtered=ordered(rows,mode,search,language);
  const selected=rows.find(r=>r.id===data?.id);
  const noSelection=!data?.name;
  const changed=data?.default!==data?.subscription;
  const languagePicker=h(PanelSection,{title:language==="ru"?"Язык":"Language"},
    ...[["steam",language==="ru"?"Как в Steam":"Match Steam"],["ru","Русский"],["en","English"]].map(
      ([value,label])=>btn("lang-"+value,(languageMode===value?"✓ ":"")+label,
        ()=>changeLanguage(value),languageMode===value)));
  if (!data) return h(PanelSection,null,text("checking",t(notice)||t("Проверяю наличие Happ…")));
  if (data.installed===false) return h(SP_REACT.Fragment,null,h(PanelSection,{title:t("Установка Happ")},
    text("install-info",t("Для подключения нужен Happ. Плагин загрузит официальный пакет 4.7.2 и установит его системную службу.")),
    btn("install",t(job)||t("Установить Happ · 85 МБ"),()=>act("install"),!!job),
    notice && text("notice",t(notice))),languagePicker);
  const compact=(key,label,onClick,disabled=false,active=false)=>h(DialogButton,{
    key, disabled:enabled && (key==="one" && busy==="ping")?false:disabledControl(key,disabled), onClick:enabled?onClick:undefined,
    "aria-disabled":disabledControl(key,disabled), "aria-current":active?"page":undefined,
    style:{flex:"1 1 0",minWidth:0,width:"auto",padding:"8px 3px",fontSize:13,
           ...(active?{boxShadow:"inset 0 -3px #66c0f4",fontWeight:700}:{})}
  },label);
  const pair=(key,...buttons)=>row(key,h(Focusable,{"flow-children":"horizontal",style:{display:"flex",gap:5}},...buttons));
  const addForm=h(SP_REACT.Fragment,null,
    row("url",h(TextField,{disabled:!enabled,label:t("Ссылка подписки"),bIsPassword:true,value:url,onChange:enabled?e=>setUrl(e.target.value):undefined})),
    btn("add",busy==="add"?t("Добавляю…"):t("Добавить подписку"),()=>act("add",{url:url.trim()}),!!job||!url.trim()));
  if(noSelection && !data.connected) return h(SP_REACT.Fragment,null,h(PanelSection,{title:t("Подключение")},
    job ? text("progress",t(job)) : addForm,
    !job && data.hasSavedList && btn("recover",t("Загрузить сохранённые серверы"),()=>act("scan")),
    notice && text("notice",t(notice))),languagePicker);
  const tabs=h(PanelSection,null,pair("tabs",
    compact("servers",t("Серверы"),()=>setSettings(false),false,!settings),
    compact("options",t("Подписки"),()=>setSettings(true),false,settings)));
  if(settings) return h(SP_REACT.Fragment,null,tabs,
    h(PanelSection,{title:t("Подписка по умолчанию")},
      ...(data.profiles||[]).map((sub,i)=>{
        const image=data.profileImages?.[sub];
        const name=image?h("img",{src:image,alt:t("Подписка ")+(i+1),style:{display:"block",maxWidth:"80%",maxHeight:30}}):
          data.profileHints?.[sub] || t("Подписка ")+(i+1);
        return btn("sub-"+sub,h("div",{style:{display:"flex",alignItems:"center",gap:6}},sub===data.default?"✓":null,name),
          ()=>act("default",{sub}),sub===data.default||preparing);
      }),
      data.stale ? btn("scan",t(job)||(data.connected?t("Загрузить список с переподключением"):t("Загрузить список серверов")),()=>act("scan",{reconnect:data.connected}),!!job)
        : !changed && btn("refresh",t(job)||(data.connected?t("Обновить с переподключением"):t("Обновить подписку")),()=>act("refresh",{reconnect:data.connected}),!!job)),
    h(PanelSection,null,addForm,notice && text("notice",t(notice))),languagePicker);
  const lastPing=pingResult?.id===data.id?pingResult:null;
  const freshSingle=lastPing?.message && !measuringHere && lastPing.time >= (selected?.tested||0)*1000;
  const latency=freshSingle ? t(lastPing.message).replace(/^(?:Пинг Happ|Happ ping):\s*/i,"")
    : selected?.ms!=null ? selected.ms+t(" мс") : selected?.tested ? t("Нет ответа") : "";
  const title=h("div",{style:{lineHeight:1.35}},
    h("strong",null,data?.name || t("Получение состояния…")),
    h("div",{style:{fontSize:12,opacity:.8,marginTop:3}},
      data ? (data.connected?t("● Подключено"):t("○ Отключено"))+(latency?"  ·  "+latency:"") : ""));
  return h(SP_REACT.Fragment,null,tabs,
    h(PanelSection,{title:t("Текущий сервер")},row("current",title),
      changed && text("choose-hint",t("Выберите сервер подписки по умолчанию.")),
      pair("actions",
        compact("connect",data.connected?t("Отключить"):t("Подключить"),()=>act(data.connected?"disconnect":"connect"),preparing||(!data.connected&&(noSelection||changed))),
        compact("one",busy==="ping"?t("Проверяю…"):t("Проверить пинг"),()=>act("ping"),noSelection||changed||!!job)),
      lastPing?.error && text("ping-error",t(lastPing.error))),
    h(PanelSection,{title:t("Серверы")+(rows.length?" · "+rows.length:"")},
      rows.length>0 && row("search",h(TextField,{disabled:!enabled,label:t("Найти сервер"),value:search,onChange:enabled?e=>{setSearch(e.target.value);setLimit(6);}:undefined})),
      pair("list-actions",
        compact("measure",data.stale && data.connected?t("Пинг с переподкл."):t("Пинг всех"),()=>act("all",{reconnect:!!(data.stale && data.connected)}),!!job),
        compact("order",mode==="ping"?t("По пингу ↑"):t("По имени А–Я"),()=>{setMode(mode==="ping"?"name":"ping");setLimit(6);},rows.length<2)),
      job && text("progress",t(job)),
      !job && data.stale && btn("scan",data.connected?t("Загрузить список с переподключением"):t("Загрузить список серверов"),()=>act("scan",{reconnect:data.connected})),
      notice && text("notice",t(notice)),
      data?.connected && rows.length>0 && text("switch-info",t("Выбор другого сервера переподключит Happ.")),
      ...filtered.slice(0,limit).map(r=>btn(r.id,h("div",{style:{display:"flex",alignItems:"center",gap:8,textAlign:"left",width:"100%"}},
        h("span",{style:{flex:1,whiteSpace:"normal",overflowWrap:"anywhere"}},(r.id===data.id?"✓ ":"")+r.name),
        h("span",{style:{whiteSpace:"nowrap",fontSize:12,opacity:.85}},r.ms!=null?r.ms+t(" мс"):r.tested?t("Нет ответа"):measuringHere?t("Ожидает"):"—")),
        ()=>act("choose",{id:r.id}),preparing||data.stale||r.id===data.id)),
      rows.length>0 && !filtered.length && text("empty",t("По этому запросу серверов нет.")),
      filtered.length>limit && btn("more",t("Показать ещё · осталось ")+(filtered.length-limit),()=>setLimit(limit+10))));

}
function PowerPanel() {
  const [power,setPower]=useState(null);
  const [pending,setPending]=useState(false);
  const [languageMode,setLanguageMode]=useState(initialLanguageMode);
  const inFlight=useRef(false);
  const mounted=useRef(false);
  const ru=(languageMode==="steam"?steamLanguage():languageMode)==="ru";
  function changeLanguage(next) {
    try { window.localStorage.setItem("happ-deck.language",next); } catch {}
    setLanguageMode(next);
  }
  async function request(enabled) {
    if(inFlight.current) return;
    inFlight.current=true;
    setPending(true);
    try {
      const state=enabled===undefined?await rpc("power",{}):await rpc("set-power",{enabled});
      if(mounted.current) setPower(state);
    } catch {
      if(mounted.current) setPower({error:ru?"Нет связи с Decky":"Could not reach Decky"});
    } finally {
      inFlight.current=false;
      if(mounted.current) setPending(false);
    }
  }
  useEffect(()=>{
    mounted.current=true;
    request();
    return ()=>{mounted.current=false;};
  },[]);
  const known=typeof power?.enabled==="boolean";
  const toggle=known?h(DFL.ToggleField,{
    label:"Happ",checked:power.enabled,disabled:pending,
    onChange:value=>request(value)
  }):null;
  return h(SP_REACT.Fragment,null,
    h(PanelSection,null,
      toggle && h(PanelSectionRow,null,toggle),
      pending && h(PanelSectionRow,null,ru?"Подождите…":"Please wait…"),
      power?.error && h(PanelSectionRow,null,String(power.error)),
      power?.error && h(PanelSectionRow,null,h(ButtonItem,{disabled:pending,
        onClick:()=>request(known?power.enabled:undefined)},ru?"Повторить":"Retry"))),
    known && h(Panel,{languageMode,changeLanguage,enabled:!pending && power.enabled && !power.error}));
}

// Two endpoints and an H-shaped route stay legible at Decky's menu icon size.
function pluginIcon() {
  return h("svg", {viewBox:"0 0 24 24", width:"1em", height:"1em", fill:"none",
    stroke:"currentColor", strokeWidth:2, strokeLinecap:"round", "aria-hidden":true},
    h("path", {d:"M5 8v12m14-16v12M5 14l14-4"}),
    h("circle", {cx:5, cy:5, r:2.5}),
    h("circle", {cx:19, cy:19, r:2.5}));
}
export default ()=>({name:"Happ", content:h(PowerPanel), icon:pluginIcon()});
