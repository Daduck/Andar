// Deploy only the reviewed edition passed as a positional directory.
export default {
  worker: {
    name: "andar-research",
    compatibilityDate: "2026-12-17",
    workersDev: false,
    previewUrls: false,
    assets: {htmlHandling: "force-trailing-slash", notFoundHandling: "none"}
  }
};
