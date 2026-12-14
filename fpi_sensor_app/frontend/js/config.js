/*
 * Front-end settings. This is the only file you need to change to point the page at another server.
 *
 * API_URL: where the API runs.
 *   ""                         same server that serves this page (the default when you use run.bat / run.sh)
 *   "http://localhost:8000"    a local API while you open this page some other way
 *   "https://sensor.my-site.com"  a deployed API (that server must allow your site in FPI_CORS_ORIGINS)
 */
window.FPI_CONFIG = {
  API_URL: "",
  SAMPLES_URL: "/samples/samples.json",   // set to "" to hide the "Try an example" menu
  DEFAULT_WAVELENGTH_NM: 1064,
  DEFAULT_FOCAL_LENGTH_MM: 200,
  HISTORY_LENGTH: 10,                     // measurements kept in the "This session" table
};
