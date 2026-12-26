const t=(n,ok)=>console.log(ok?'OK  ':'FOUT',n);
const m={id:1,name:'a',ext:'3mf',folder:'',size:1,added:1,status:'ok',cats:[],info:null,dims:null,path:'/p',container:'',member:'',can_rename:true,printed:'',notes:'',source_url:'',favorite:false};
L.printers=[]; L.logs={};
L.d={categories:[],models:[m],spoolman:false,local:false,slicer:{name:'Bambu Studio',scheme:'bambustudio://open?file='}};
let h=sideHTML(m); t('knop "Openen in Bambu Studio" altijd aanwezig', h.includes('id="vslic"')&&h.includes('Openen in Bambu Studio'));
t('"Openen met standaardprogramma" niet als de app niet lokaal draait', !h.includes('id="vopen"'));
L.d.local=true; h=sideHTML(m); t('... wel als de gebruiker op dezelfde computer zit', h.includes('id="vopen"'));
L.d.slicer={name:'<OrcaSlicer>',scheme:'x'}; t('slicernaam wordt ge-escaped', sideHTML(m).includes('Openen in &lt;OrcaSlicer&gt;'));


// eigen slicer
L.d.slicer={name:'Bambu Studio',std:'Bambu Studio',own:''}; ME.auth=true; ME.can_download=true;
h=sideHTML(m); t('eigen slicer: keuzelijst met de standaard bovenaan', h.includes('id="vslp"')&&h.includes('Standaard (Bambu Studio)')&&h.includes('Openen in Bambu Studio'));
apiImpl=async()=>({ok:true}); await setSlicer('cura');
t('  keuze gaat naar de server en de knop volgt', apiCalls.some(c=>c[0]==='/api/me/prefs'&&c[2].slicer==='cura')&&els['#vslic'].textContent.includes('UltiMaker Cura')&&sideHTML(m).includes('Openen in UltiMaker Cura'));
t('  ook voor wie alleen mag bekijken en downloaden', sideHTMLViewer(m).includes('id="vslp"')); ME.can_download=false; t('  niet zonder downloadrecht', !sideHTMLViewer(m).includes('id="vslp"')); ME.can_download=true;
L.d.slicer.own=''; ME.auth=false; let nr=apiCalls.length; await setSlicer('orcaslicer');
t('  zonder accounts bewaart de browser de keuze', apiCalls.length===nr&&sideHTML(m).includes('Openen in OrcaSlicer')); localStorage.removeItem('slicer');
