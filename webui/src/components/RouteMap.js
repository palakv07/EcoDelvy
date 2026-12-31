import React, { useEffect, useState } from 'react';
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { colorFor } from '../problem';

const OSRM_URL = process.env.REACT_APP_OSRM_URL || 'https://router.project-osrm.org';

const badge = (text, color) => L.divIcon({
  className: 'pin', html: `<span style="background:${color}">${text}</span>`, iconSize: [26, 26],
});

function Fit({ points }) {
  const map = useMap();
  const signature = JSON.stringify(points);
  useEffect(() => {
    map.fitBounds(JSON.parse(signature), { padding: [32, 32], maxZoom: 14, animate: false });
  }, [signature, map]);
  return null;
}

/** Road geometry per route; straight dashed lines until (or unless) OSRM answers. */
function useRoadPaths(routes) {
  const [paths, setPaths] = useState({});
  useEffect(() => {
    const controller = new AbortController();
    setPaths({});
    (async () => {
      for (const route of routes) {
        const coords = route.stops.map((s) => `${s.location[1]},${s.location[0]}`).join(';');
        try {
          const response = await fetch(`${OSRM_URL}/route/v1/driving/${coords}?overview=full&geometries=geojson`,
            { signal: controller.signal });
          const data = await response.json();
          const line = data.routes[0].geometry.coordinates.map(([lon, lat]) => [lat, lon]);
          setPaths((current) => ({ ...current, [route.vehicle_id]: line }));
        } catch {
          if (controller.signal.aborted) return;
        }
      }
    })();
    return () => controller.abort();
  }, [routes]);
  return paths;
}

export default function RouteMap({ depot, routes, dropped, active }) {
  const paths = useRoadPaths(routes);
  const focus = routes.find((r) => r.vehicle_id === active);
  const points = focus
    ? focus.stops.map((s) => s.location)
    : [depot, ...routes.flatMap((r) => r.stops.map((s) => s.location)), ...dropped.map((d) => d.location)];

  return (
    <MapContainer center={depot} zoom={9} className="map" scrollWheelZoom={false} zoomAnimation={false}>
      <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' />
      <Fit points={points} />
      {routes.map((route, index) => {
        const dim = focus && focus !== route;
        const road = paths[route.vehicle_id];
        return (
          <Polyline key={route.vehicle_id} positions={road || route.stops.map((s) => s.location)}
            pathOptions={{ color: colorFor(index), weight: dim ? 2 : 4, opacity: dim ? 0.25 : 0.85, dashArray: road ? null : '6 8' }} />
        );
      })}
      {routes.map((route, index) => (focus && focus !== route ? null : route.stops.slice(1, -1).map((stop, n) => (
        <Marker key={`${route.vehicle_id}-${stop.customer_id}`} position={stop.location}
          icon={badge(n + 1, colorFor(index))}>
          <Tooltip>{stop.name}, {route.vehicle_id}, service {stop.start}, {stop.demand} units</Tooltip>
        </Marker>
      ))))}
      {dropped.map((d) => (
        <CircleMarker key={d.customer_id} center={d.location} radius={8} pathOptions={{ color: '#b3261e' }}>
          <Tooltip>Not served: {d.name}</Tooltip>
        </CircleMarker>
      ))}
      <Marker position={depot} icon={badge('D', '#14222e')}><Tooltip>Depot</Tooltip></Marker>
    </MapContainer>
  );
}
