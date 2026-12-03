/**
 * TAJ DONATOR static storefront Worker.
 * The Python Telegram bot stays in the repository root and is not built here.
 */
export default {
  async fetch(request, env) {
    return env.ASSETS.fetch(request);
  },
};
