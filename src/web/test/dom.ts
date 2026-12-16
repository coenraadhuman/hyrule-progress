// A made-up browser for the page's tests (bunfig.toml preloads this first): happy-dom's window, at a local address
// as the app's own window would be.
import { GlobalRegistrator } from '@happy-dom/global-registrator';

GlobalRegistrator.register({ url: 'http://localhost:8790/' });
