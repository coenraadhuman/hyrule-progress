// Whether the page is the phone view (another device on the network): the app says so, as it knows the listener a
// request came in on, so this PC behind a domain of its own (a tunnel, a proxy) is still this PC. The address decides
// only while the app doesn't answer.
const THIS_PC = ['localhost', '127.0.0.1', '[::1]'];

export const remoteOf = (ping: { remote?: boolean } | null, hostname: string): boolean =>
  ping?.remote ?? !THIS_PC.includes(hostname);
