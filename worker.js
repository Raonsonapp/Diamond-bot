/**
 * TAJ DONATOR website static asset Worker.
 *
 * The Telegram bot remains the existing Python application. This Worker
 * serves the website only; it does not start a second bot or access secrets.
 * Website-to-bot API integration will be added through server-side endpoints.
 */
export default {
  async fetch(request, env) {
    return env.ASSETS.fetch(request);
  },
};
