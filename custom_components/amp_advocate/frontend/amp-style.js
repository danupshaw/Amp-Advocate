export const AMP_CSS=`
:host{display:block;height:100%;min-height:0}
.shell{display:flex;flex-direction:column;padding:0;overflow:hidden;height:100%;min-height:0;background:var(--cr-grad);--warning:#99561a;--section-gap:12px}
.shell.dark{--warning:#ffbd82}
.app-header{margin:0;position:relative;flex:none;display:grid;grid-template-columns:minmax(54px,1fr) auto minmax(54px,1fr);align-items:center;padding:8px max(12px,env(safe-area-inset-right)) 8px max(12px,env(safe-area-inset-left));padding-top:max(8px,env(safe-area-inset-top));border-bottom:1px solid var(--cr-line);background:var(--cr-bg);z-index:8}
.app-header .heading{display:flex;align-items:center;justify-content:center;gap:10px;min-width:0}
.app-header .logo{width:48px;height:48px}
.app-header h1{font-size:clamp(20px,3vw,29px);line-height:1.6;white-space:normal;text-align:center;margin:0}
.app-header .icon{margin-left:4px}.app-header .version{justify-self:end;white-space:nowrap;font-size:11px}
.top-space,.bottom-space{flex:none;position:relative}
.hosted-navigation.top{z-index:7;position:relative}.hosted-navigation.bottom{z-index:7;position:relative}
.amp-scroll{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;padding:12px clamp(10px,2.5vw,28px) max(18px,env(safe-area-inset-bottom));}
.content{max-width:1120px;margin:auto}
.amp-nav{display:grid;grid-template-columns:minmax(0,1fr) minmax(125px,220px) auto;gap:10px;align-items:end;background:var(--cr-surface);border:1px solid var(--cr-line);border-radius:16px;padding:10px 12px;margin-bottom:14px}
.amp-nav label{font-size:12px;color:var(--cr-muted);display:grid;gap:3px}
.amp-nav select{font-size:15px;min-height:34px}
.amp-name svg{display:inline-block;width:23px;height:23px;vertical-align:middle;margin-right:8px;color:var(--cr-secondary)}.amp-name{font:400 clamp(21px,3vw,27px)/1.65 var(--signature);margin:0}.title-row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.meta{color:var(--cr-muted);font-size:13px;margin:2px 0 8px}
.connection{display:inline-flex;align-items:center;gap:6px;color:var(--cr-muted);font-size:12px}.connection:before{content:"";width:8px;height:8px;background:var(--cr-muted);border-radius:100%}.connection.online:before{background:var(--cr-success)}
.amp-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:12px;align-items:start}
.amp-card{background:var(--cr-surface);border:1px solid var(--cr-line);border-radius:20px;padding:13px;min-width:0;box-shadow:0 2px 6px #0001}
.amp-card.hero{background:var(--cr-grad);border:2px solid var(--cr-accent);box-shadow:0 0 10px #ff914d44}
.amp-card h2{font:400 17px/1.8 var(--signature);margin:0 0 8px;overflow-wrap:anywhere}
.control{padding:10px 0;border-bottom:1px solid var(--cr-line);min-width:0}.control:last-child{border-bottom:0;padding-bottom:2px}
.control-title{display:flex;align-items:center;justify-content:space-between;gap:7px;margin-bottom:5px;font-weight:600;overflow-wrap:anywhere}
.control-title .value{font-family:var(--signature);font-weight:400;white-space:nowrap;color:var(--cr-text);font-size:16px}
.control .hint{font-size:11px;color:var(--cr-muted);margin-top:4px;overflow-wrap:anywhere}
.control-readout{font-size:14px;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--cr-text)}
.control .number-row{display:grid;grid-template-columns:minmax(0,1fr) 70px;gap:8px;align-items:center}
.control .number-row input[type=number]{padding:4px;width:100%;text-align:center}
.control .console-fader.horizontal{margin:0;height:38px}
.control .fader-track{width:100%;height:29px}
.control .ticks{height:5px}
.control select:disabled,.control input:disabled{opacity:.65}
.control .toggle{display:flex;gap:8px}.toggle button{min-width:60px}
.control .value.large{font-size:23px}
.readonly{color:var(--cr-muted);font-size:11px}
.warning{color:var(--warning)}
.danger{color:var(--cr-error)}
.status-area{margin:10px 0;padding:8px 12px;background:var(--cr-surface);border:1px solid var(--cr-line);border-radius:12px;overflow-wrap:anywhere}
.speaker-map{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:8px 0}
.speaker-tile{border:1px solid var(--cr-line);border-radius:12px;background:var(--cr-nested);padding:9px 3px;text-align:center;font-size:12px}
.speaker-tile svg{margin:0 auto 4px;color:var(--cr-secondary)}
.speaker-tile.native{border-color:var(--cr-secondary)}.speaker-tile.upmixed{border-color:var(--cr-accent);box-shadow:0 0 8px #ff914d85}
.remote-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;max-width:330px;margin:12px auto}
.remote-grid button{min-height:42px}
.remote-grid .blank{visibility:hidden}.remote-grid .enter{background:var(--cr-accent);color:var(--cr-accent-ink)}
.manager-card{border:1px solid var(--cr-line);border-radius:15px;background:var(--cr-surface);padding:10px;margin:8px 0}
.manager-card .body{padding:12px;border-top:1px solid var(--cr-line)}
.manager-card .fields{margin-top:10px}
.manager-card summary{padding:7px 0;overflow-wrap:anywhere}
.manager-card textarea{font:12px/1.6 ui-monospace,monospace;min-height:170px}
.savebar{background:var(--cr-bg);padding:10px 12px max(10px,env(safe-area-inset-bottom));border-top:1px solid var(--cr-line);display:flex;flex-wrap:wrap;gap:9px;align-items:center;flex:none}
dialog{color:var(--cr-text);background:var(--cr-surface);border:1px solid var(--cr-line);border-radius:18px;max-width:min(94%,470px);padding:18px;max-height:85dvh;overflow:auto;box-shadow:0 8px 30px #0006}dialog::backdrop{background:var(--cr-overlay)}
dialog h2{font:400 20px/1.65 var(--signature);margin:0 0 7px}
.actions{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:8px 0}
.amp-grid .actions{margin-bottom:0}
button{padding:4px 15px;border-radius:9999px;min-height:0;line-height:20px;font-size:16px;white-space:normal}
button.icon{width:32px;height:32px;min-height:32px;padding:0;border-radius:50%}
button.selected:not(.icon){color:var(--cr-text);background:var(--cr-surface);border:1px solid var(--cr-line);box-shadow:0 0 8px 2px #ff914d85}
.status-area[hidden]{display:none}
.dialog-heading{display:flex;justify-content:space-between;align-items:center;gap:10px}.menu-list{display:grid;gap:8px;min-width:min(320px,74vw)}.menu-list button{text-align:left}
.eq-card{grid-column:1/-1}.eq-plot{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));gap:7px;overflow-x:auto;padding:10px 0}.eq-band{display:grid;grid-template-rows:auto 150px 2.2em;align-items:start;justify-items:center;gap:7px;min-width:28px}.eq-band .value{font-family:var(--signature);font-size:12px;white-space:nowrap}.eq-band input[type=range]{appearance:none;writing-mode:vertical-lr;direction:rtl;width:26px;height:150px;margin:0;background:transparent;cursor:pointer}.eq-band input[type=range]::-webkit-slider-runnable-track{width:8px;background:var(--cr-line);border-radius:4px}.eq-band input[type=range]::-webkit-slider-thumb{appearance:none;width:24px;height:14px;margin-left:-8px;border:1px solid #343434;border-radius:3px;background:linear-gradient(0deg,#555,#bfbfbf,#555);box-shadow:0 1px 5px #0005}.eq-band input[type=range]::-moz-range-track{width:8px;background:var(--cr-line);border-radius:4px}.eq-band input[type=range]::-moz-range-thumb{width:24px;height:14px;border:1px solid #343434;border-radius:3px;background:linear-gradient(0deg,#555,#bfbfbf,#555)}.eq-label{font-size:10px;text-align:center;overflow-wrap:anywhere}
@container(max-width:550px){.app-header{grid-template-columns:44px minmax(0,1fr) 44px;gap:5px}.app-header .logo{width:36px;height:36px}.app-header h1{font-size:20px}.amp-nav{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.amp-nav>button{grid-column:1/-1;justify-self:end}.amp-card{padding:11px}.manager-card .body{padding:6px}.map-card .body{padding:8px}.amp-scroll{padding:10px}.remote-grid{gap:10px}.amp-name{font-size:21px}}
@container(max-width:340px){.app-header h1{font-size:17px}.app-header .logo{width:30px;height:30px}.amp-nav{grid-template-columns:1fr}.amp-nav>button{grid-column:auto}}
`;
export const RELEASE_020_CSS=`
/* Owner-approved compact rounded rectangle variation of shared control theme. */
/* Match the specificity of inherited Crescendo host padding. Safe areas belong to header and toolbar, not the shell. */
.shell:not(.external-shell){padding:0;overflow:hidden;}
button:not(.icon):not(.info-button){border-radius:8px;padding:4px 12px;min-height:30px}
.amp-nav{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.amp-nav>button{grid-column:1/-1;width:100%;justify-self:stretch}
.amp-nav label>span{display:flex;align-items:center;gap:5px}
.info-button{display:inline-flex;vertical-align:middle;align-items:center;justify-content:center;color:var(--cr-secondary);background:transparent;border:0;border-radius:6px;padding:0 3px;margin:0 2px;min-width:25px;min-height:25px;font:600 18px/1 sans-serif;box-shadow:none}
.info-button:focus-visible{outline:2px solid var(--cr-accent);outline-offset:1px}
.control-title>span:first-child{display:inline-flex;align-items:center;flex-wrap:wrap}
.overview-card{margin-bottom:12px}.page-refresh{display:flex;justify-content:flex-end;align-items:center;gap:4px;margin:4px 0 8px}.save-actions .info-button{flex:0 0 auto}
.field-title{display:flex;align-items:center;gap:4px;flex-wrap:wrap}.overview-status{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.overview-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 16px;align-items:start}
.overview-controls .control{min-width:0}
.overview-controls .control:first-child{padding-top:5px}
.paired-player{display:flex;gap:12px;align-items:center;background:var(--cr-surface);border:1px solid var(--cr-line);border-radius:12px;padding:10px;margin-top:10px;min-width:0}
.paired-art{width:100px;max-width:30%;aspect-ratio:1;object-fit:cover;border-radius:8px}
.paired-meta{flex:1;min-width:0;overflow-wrap:anywhere}.paired-meta progress{width:100%;accent-color:var(--cr-accent)}
.receiver-remote{max-width:640px;margin:auto}
.remote-power,.quick-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.quick-grid{grid-template-columns:repeat(4,minmax(0,1fr));margin:8px 0}
.remote-volume{justify-content:center}.remote-volume .value{font-family:var(--signature)}
.advanced-diagnostics{margin-top:12px}.advanced-diagnostics summary{cursor:pointer;font-weight:600}.advanced-diagnostics .body{padding:9px}
.savebar{position:relative;z-index:9;margin:0;padding:6px max(12px,env(safe-area-inset-right)) calc(6px + env(safe-area-inset-bottom)) max(12px,env(safe-area-inset-left));gap:6px;background:var(--cr-bg);flex-direction:column;align-items:stretch;box-sizing:border-box}
.savebar[hidden]{display:none}.save-actions{display:flex;gap:8px}.save-actions button{flex:1}
.save-feedback:empty{display:none}.save-feedback{font-size:13px;text-align:center;overflow-wrap:anywhere}.save-feedback.error{color:var(--cr-error)}
.settings-open .amp-scroll{padding-bottom:12px}.settings-open .bottom-space:empty{min-height:0}
.leave-options{display:grid;gap:8px}
dialog{max-height:calc(100dvh - 40px - env(safe-area-inset-top) - env(safe-area-inset-bottom));max-width:min(calc(100% - 28px),470px);box-sizing:border-box}
@container(max-width:550px){.overview-controls{grid-template-columns:minmax(0,1fr)}.amp-nav>button{justify-self:stretch}.receiver-remote{width:100%;box-sizing:border-box}.quick-grid{gap:6px}.quick-grid button{padding-inline:4px}.paired-art{width:76px}.amp-scroll{padding-bottom:max(12px,env(safe-area-inset-bottom))}.settings-open .amp-scroll{padding-bottom:12px}}
@container(max-width:340px){.amp-nav{grid-template-columns:1fr}.quick-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
`;
