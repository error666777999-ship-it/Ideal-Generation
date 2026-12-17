import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', 'frontend', 'assets', 'avatars');
await mkdir(root, { recursive: true });
const palettes = [
  ['#e6b58d','#473124','#d963a0','#f0d45c','#4aa7b6'],['#f0c9a1','#28252d','#7470ca','#f5a34c','#60b68b'],
  ['#c78f6f','#3a2925','#63a9cf','#f4cd55','#e67577'],['#f3d2b5','#a75b39','#9e70d0','#80c779','#f29458'],
  ['#986a55','#201d2c','#e37c9e','#5eb3b0','#d9b952'],['#e3aa8c','#554050','#67ad65','#edbd57','#7d8de0'],
  ['#f0c29c','#ddad63','#488dbb','#d87656','#68bdad'],['#b98266','#332c3b','#bf75d5','#e6cb69','#63a2d9'],
];
const names = ['Лея','Мира','Рин','Нова','Сая','Эли','Кай','Тори','Ари','Фэй','Юна','Лио','Мэй','Рэй','Зоя','Иви','Нико','Ася','Тэм','Кира','Ори','Люми','Ро','Эн','Тая','Ян','Сол','Вега','Мика','Ирис','Руми','Кэс'];
const svg = (i, p) => {
  const [skin,hair,shirt,accent,eye]=p, style=i%4, hairFront=style===0?'<path d="M23 29h7v6h-4v6h-5v-8h2zm28 0h5v13h-5v-6h-5v-5h5z"/>':style===1?'<path d="M22 29h8v6h-6v15h-5V33h3zm29 0h6v18h-5V36h-5v-6h4z"/>':style===2?'<path d="M22 29h9v6h-7v8h-5v-9h3zm27 0h8v7h3v8h-5v-9h-6z"/>':'<path d="M22 29h9v5h-7v13h-5V33h3zm28 0h8v18h-5V35h-5z"/>';
  const head=(i%7===1)?`<path fill="${accent}" d="M20 19h9v5h-9zm30 0h9v5h-9z"/>`:'';
  const glasses=i%6===4?'<path d="M25 36h9v7h-9zm17 0h9v7h-9zM34 38h8v2h-8z" fill="none" stroke="#5bd5c0" stroke-width="2"/>':'';
  const hairShape=style===3?'<path d="M20 26h7v9h-5v8h-4V31h2zm31 0h7v15h-4v-8h-5z"/>':'';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" shape-rendering="crispEdges"><rect width="80" height="80" rx="18" fill="#211930"/><rect x="5" y="5" width="70" height="70" rx="15" fill="${['#3e294f','#302b50','#4b2c4d','#293e4d'][i%4]}"/><path fill="#000" opacity=".2" d="M17 69V55h5V42h5V29h26v13h5v13h5v14z"/><path fill="${shirt}" d="M14 80V63h8V51h8V46h20v5h8v12h8v17z"/><path fill="${accent}" d="M35 48h10v13H35zM17 65h14v4H17zm32 0h14v4H49z"/><rect x="30" y="41" width="20" height="10" fill="${skin}"/><rect x="24" y="19" width="32" height="29" fill="${skin}"/><rect x="20" y="24" width="5" height="12" fill="${skin}"/><rect x="55" y="24" width="5" height="12" fill="${skin}"/><path fill="${hair}" d="M20 30V18h5v-5h30v5h5v13h-5V24h-5v-5H30v5h-5v11h-5z"/>${hairShape}<rect x="29" y="31" width="5" height="5" fill="${eye}"/><rect x="46" y="31" width="5" height="5" fill="${eye}"/><rect x="36" y="40" width="9" height="2" fill="#8f4d58"/>${hairFront.replace('<path ',`<path fill="${hair}" `)}${glasses}${head}<rect x="4" y="4" width="72" height="72" rx="16" fill="none" stroke="#ffffff" stroke-opacity=".17" stroke-width="2"/></svg>`;
};
const manifest=[];
for(let i=0;i<32;i++){const id=`avatar-${String(i+1).padStart(2,'0')}`;const file=`${id}.svg`;await writeFile(join(root,file),svg(i,palettes[i%palettes.length]),'utf8');manifest.push({id,name:names[i],src:`assets/avatars/${file}`,free:true});}
await writeFile(join(root,'manifest.json'),JSON.stringify(manifest,null,2)+'\n','utf8');
console.log(`Generated ${manifest.length} free voxel avatars in ${root}`);
