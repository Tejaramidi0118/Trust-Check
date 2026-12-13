// Keep the public reference separate from the media submitted for screening.
export function socialPost(value: string) {
  let link: URL;
  try { link = new URL(value); } catch { return; }
  if (link.protocol !== 'https:' || link.port || link.username || link.password) return;
  const host = link.hostname.replace(/^www\./, '');
  const path = link.pathname.replace(/\/$/, '');
  if (['youtu.be', 'youtube.com', 'm.youtube.com'].includes(host)) {
    const id = host === 'youtu.be' ? path.slice(1) : path === '/watch'
      ? link.searchParams.get('v') : path.match(/^\/(?:shorts|live|embed)\/([\w-]+)$/)?.[1];
    if (id && /^[\w-]{11}$/.test(id)) return {name:'YouTube', href:'https://www.youtube.com/watch?v='+id};
  }
  if (['instagram.com', 'instagr.am'].includes(host) && /^\/(?:reel|p|tv)\/[\w-]{5,32}$/.test(path))
    return {name:'Instagram', href:'https://www.instagram.com'+path+'/'};
  const status = path.match(/^\/(?:[\w]{1,30}|i\/web)\/status\/(\d{5,22})(?:\/video\/\d+)?$/);
  if (['x.com', 'twitter.com', 'mobile.twitter.com'].includes(host) && status)
    return {name:'X', href:'https://x.com/i/status/'+status[1]};
}
