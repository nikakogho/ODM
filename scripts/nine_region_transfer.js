// Keep only compact, per-frame cell masks in the private cache.
function mask(ids){
  const bytes=Buffer.alloc(48*24*24/8);
  for(const i of ids){
    if(!Number.isInteger(i)||i<0||i>=bytes.length*8)throw Error('Invalid cell');
    bytes[bytes.length-1-(i>>3)]|=1<<(i&7);
  }
  return bytes.toString('hex').replace(/^0+/,'')||'0';
}
process.stdout.write(JSON.stringify(tasks.map(evaluate)));
