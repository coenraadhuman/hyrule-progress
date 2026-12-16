// The parts of OpenLayers the page uses (core/web/app.js), bundled by bun into one script that sets the global `ol`:
// `bun run build:web` writes core/web/vendor/ol.js and ol.css (generated, not committed; the release build makes them).
// Only what is imported here goes into the bundle, so add a part here before using it in the page.
import 'ol/ol.css';
import Feature from 'ol/Feature.js';
import Map from 'ol/Map.js';
import Overlay from 'ol/Overlay.js';
import View from 'ol/View.js';
import { defaults as defaultControls } from 'ol/control/defaults.js';
import { linear } from 'ol/easing.js';
import { boundingExtent, buffer } from 'ol/extent.js';
import LineString from 'ol/geom/LineString.js';
import Point from 'ol/geom/Point.js';
import { defaults as defaultInteractions } from 'ol/interaction/defaults.js';
import TileLayer from 'ol/layer/Tile.js';
import VectorLayer from 'ol/layer/Vector.js';
import WebGLVectorLayer from 'ol/layer/WebGLVector.js';
import Projection from 'ol/proj/Projection.js';
import TileImage from 'ol/source/TileImage.js';
import VectorSource from 'ol/source/Vector.js';
import CircleStyle from 'ol/style/Circle.js';
import Fill from 'ol/style/Fill.js';
import Icon from 'ol/style/Icon.js';
import Stroke from 'ol/style/Stroke.js';
import Style from 'ol/style/Style.js';
import Text from 'ol/style/Text.js';
import TileGrid from 'ol/tilegrid/TileGrid.js';

globalThis.ol = {
  Feature, Map, Overlay, View, defaultControls, defaultInteractions, linear, boundingExtent, buffer,
  LineString, Point, TileLayer, VectorLayer, WebGLVectorLayer, Projection, TileImage, VectorSource,
  CircleStyle, Fill, Icon, Stroke, Style, Text, TileGrid,
};
