(() => {
  const atlasScale = 5;
  const palettes = {
    skin: '#e6bb93', hair: '#e6ddc3', outfit: '#eee8db', detail: '#e8b94e', eyes: '#55ad63'
  };
  const maps = {
    head: { front:[8,8,8,8], back:[24,8,8,8], right:[0,8,8,8], left:[16,8,8,8], top:[8,0,8,8], bottom:[16,0,8,8] },
    body: { front:[20,20,8,12], back:[32,20,8,12], right:[16,20,4,12], left:[28,20,4,12], top:[20,16,8,4], bottom:[28,16,8,4] },
    legR: { front:[4,20,4,12], back:[12,20,4,12], right:[0,20,4,12], left:[8,20,4,12], top:[4,16,4,4], bottom:[8,16,4,4] },
    legL: { front:[20,52,4,12], back:[28,52,4,12], right:[16,52,4,12], left:[24,52,4,12], top:[20,48,4,4], bottom:[24,48,4,4] }
  };
  function partMaps(side, armWidth) {
    if (side === 'right') return { front:[44,20,armWidth,12], back:[52,20,armWidth,12], right:[40,20,4,12], left:[48,20,4,12], top:[44,16,armWidth,4], bottom:[48,16,armWidth,4] };
    return { front:[armWidth===3?36:44,52,armWidth,12], back:[armWidth===3?44:52,52,armWidth,12], right:[armWidth===3?32:40,52,4,12], left:[armWidth===3?39:48,52,4,12], top:[armWidth===3?36:44,48,armWidth,4], bottom:[armWidth===3?40:48,48,armWidth,4] };
  }
  function cube(parent, name, size, center, faceMap, colorKey, imageUrl) {
    const [w,h,d]=size, [x,y,z]=center;
    const node=document.createElement('div'); node.className=`voxel-part part-${name}`;
    node.style.width=`${w*atlasScale}px`; node.style.height=`${h*atlasScale}px`;
    node.style.transform=`translate3d(${(x-w/2)*atlasScale}px,${(y-h/2)*atlasScale}px,${z*atlasScale}px)`;
    const faces={
      front:[w,h,`translate(-50%,-50%) translateZ(${d*atlasScale/2}px)`],
      back:[w,h,`translate(-50%,-50%) rotateY(180deg) translateZ(${d*atlasScale/2}px)`],
      right:[d,h,`translate(-50%,-50%) rotateY(90deg) translateZ(${w*atlasScale/2}px)`],
      left:[d,h,`translate(-50%,-50%) rotateY(-90deg) translateZ(${w*atlasScale/2}px)`],
      top:[w,d,`translate(-50%,-50%) rotateX(90deg) translateZ(${h*atlasScale/2}px)`],
      bottom:[w,d,`translate(-50%,-50%) rotateX(-90deg) translateZ(${h*atlasScale/2}px)`]
    };
    for(const [face,[fw,fh,transform]] of Object.entries(faces)){
      const el=document.createElement('i');el.className=`voxel-face face-${face}`;
      el.style.width=`${fw*atlasScale}px`;el.style.height=`${fh*atlasScale}px`;el.style.transform=transform;
      el.style.backgroundColor=palettes[colorKey]||'#eee8db';
      const uv=faceMap[face];
      if(imageUrl&&uv){el.style.backgroundImage=`url("${imageUrl}")`;el.style.backgroundSize=`${64*atlasScale}px ${64*atlasScale}px`;el.style.backgroundPosition=`-${uv[0]*atlasScale}px -${uv[1]*atlasScale}px`;}
      node.appendChild(el);
    }
    parent.appendChild(node);return node;
  }
  window.IdealSkinEditor = class {
    constructor(stage){this.stage=stage;this.model=stage.querySelector('.skin-model');this.yaw=-24;this.pitch=-8;this.modelType='classic';this.imageUrl='';this.textureCleared=false;this.colors={...palettes};this.drag=null;this.render();this.bindDrag()}
    render(){this.model.replaceChildren();cube(this.model,'head',[8,8,8],[0,-12,0],maps.head,'skin',this.imageUrl);cube(this.model,'body',[8,12,4],[0,-2,0],maps.body,'outfit',this.imageUrl);const aw=this.modelType==='slim'?3:4, armMapR=partMaps('right',aw),armMapL=partMaps('left',aw);cube(this.model,'arm-right',[aw,12,4],[6,-2,0],armMapR,'skin',this.imageUrl);cube(this.model,'arm-left',[aw,12,4],[-6,-2,0],armMapL,'skin',this.imageUrl);cube(this.model,'leg-right',[4,12,4],[-2,10,0],maps.legR,'outfit',this.imageUrl);cube(this.model,'leg-left',[4,12,4],[2,10,0],maps.legL,'outfit',this.imageUrl);if(!this.imageUrl){cube(this.model,'hair-cap',[8,2,8.1],[0,-17,0],{},'hair');cube(this.model,'hair-fringe',[4,1,.2],[0,-12.6,4.15],{},'hair');cube(this.model,'eye-left',[1,1,.2],[-2,-11.3,4.15],{},'eyes');cube(this.model,'eye-right',[1,1,.2],[2,-11.3,4.15],{},'eyes');cube(this.model,'outfit-detail',[1,8,.2],[0,-2,2.15],{},'detail')}this.paint();this.rotate(0,0)}
    setModel(type){this.modelType=type==='slim'?'slim':'classic';this.render()}
    setColor(key,value){if(!(key in this.colors))return;this.colors[key]=value;if(!this.imageUrl){const targets={skin:['head','arm-right','arm-left'],hair:['hair-cap','hair-fringe'],outfit:['body','leg-right','leg-left'],detail:['outfit-detail'],eyes:['eye-left','eye-right']};for(const name of targets[key]||[])this.model.querySelectorAll(`.part-${name} .voxel-face`).forEach(f=>f.style.backgroundColor=value);} }
    paint(){for(const [key,value] of Object.entries(this.colors))this.setColor(key,value)}
    loadSkin(file){return new Promise((resolve,reject)=>{if(!file||file.type!=='image/png'){reject(new Error('Выбери PNG-файл скина.'));return}const img=new Image();img.onload=()=>{if(img.naturalWidth!==64||img.naturalHeight!==64){URL.revokeObjectURL(img.src);reject(new Error('Поддерживается стандартный PNG-скин 64×64.'));return}if(this.objectUrl)URL.revokeObjectURL(this.objectUrl);this.objectUrl=img.src;this.imageUrl=img.src;this.textureCleared=false;const reader=new FileReader();reader.onload=()=>{this.exportedDataUrl=reader.result;this.render();resolve()};reader.onerror=()=>reject(new Error('Не удалось прочитать PNG-файл.'));reader.readAsDataURL(file)};img.onerror=()=>reject(new Error('Не удалось прочитать файл скина.'));img.src=URL.createObjectURL(file)})}
    loadDataUrl(dataUrl){return new Promise((resolve,reject)=>{if(typeof dataUrl!=='string'||!dataUrl.startsWith('data:image/png;base64,')){reject(new Error('Некорректная текстура PNG.'));return}const img=new Image();img.onload=()=>{if(img.naturalWidth!==64||img.naturalHeight!==64){reject(new Error('Текстура должна быть PNG 64×64.'));return}this.imageUrl=dataUrl;this.exportedDataUrl=dataUrl;this.textureCleared=false;this.render();resolve()};img.onerror=()=>reject(new Error('Не удалось прочитать PNG-текстуру.'));img.src=dataUrl})}
    rotate(dx,dy){if(dx||dy){this.yaw+=dx;this.pitch=Math.max(-35,Math.min(25,this.pitch+dy))}this.model.style.transform=`rotateX(${this.pitch}deg) rotateY(${this.yaw}deg)`}
    bindDrag(){this.stage.addEventListener('pointerdown',e=>{this.drag=[e.clientX,e.clientY];this.stage.setPointerCapture(e.pointerId)});this.stage.addEventListener('pointermove',e=>{if(!this.drag)return;const dx=e.clientX-this.drag[0],dy=e.clientY-this.drag[1];this.drag=[e.clientX,e.clientY];this.rotate(dy?0:dx*.7,dy*.45)});this.stage.addEventListener('pointerup',()=>this.drag=null);this.stage.addEventListener('pointercancel',()=>this.drag=null)}
    reset(){this.yaw=-24;this.pitch=-8;this.rotate(0,0)}
    serialize(){return {model_type:this.modelType,colors:{...this.colors}}}
    setColors(colors){if(colors&&typeof colors==='object'){for(const [k,v] of Object.entries(colors))if(k in this.colors)this.colors[k]=v}this.render()}
    exportTexture(){return this.exportedDataUrl||null}
  };
})();
