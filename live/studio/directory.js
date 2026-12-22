// The photographed district has its own address book. Keep searches tied to
// its published labels, independently of the later physical model.
export function catalog(data){
  const parts=[...data.blocks,...data.zones];
  const byId=new Map([...parts,...data.strips].map(b=>[b.id,b]));
  const categories=new Map();
  for(const c of data.categories){
    const members=parts.filter(b=>b.key===c.key);
    const term=[c.cn,c.en,c.aliases,c.section,...members.map(b=>[b.cn,b.en,b.row].join(' '))].join(' ').toLowerCase();
    categories.set(c.key,{...c,members,term});
  }
  function search(text){
    const value=text.normalize('NFKC').trim().toLowerCase(), id=value.toUpperCase();
    const exact=byId.get(id);
    if(exact)return {choices:[categories.get(exact.key)],focus:exact.id};
    if(categories.has(id))return {choices:[categories.get(id)]};
    const words=value.split(/[\s-]+/);
    const choices=[...categories.values()].filter(c=>words.every(w=>c.term.includes(w))||
      c.members.some(b=>b.id.startsWith(id)));
    return {choices};
  }
  return {categories,byId,search};
}
export const spot=c=>'<i class="swatch" aria-hidden="true" style="--swatch:'+c.color+'"></i>';
