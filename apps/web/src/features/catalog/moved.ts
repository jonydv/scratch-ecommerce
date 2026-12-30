/** The list with one id taken to where another one is. */
export function moved(ids: string[], dragged: string, onto: string): string[] {
  const from = ids.indexOf(dragged);
  const to = ids.indexOf(onto);
  if (from < 0 || to < 0 || from === to) return ids;
  const next = ids.filter((id) => id !== dragged);
  next.splice(to, 0, dragged);
  return next;
}
