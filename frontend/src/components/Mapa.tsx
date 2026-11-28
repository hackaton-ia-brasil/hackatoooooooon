import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { MapPin } from "lucide-react";
import { Component, useEffect, type ReactNode } from "react";
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from "react-leaflet";
import type { Posicao } from "../geo";

const PINO = L.divIcon({
  className: "pino",
  html: `<svg width="48" height="48" viewBox="0 0 24 24" fill="#D7263D" stroke="#fff" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3" fill="#fff"/></svg>`,
  iconSize: [48, 48],
  iconAnchor: [24, 46],
});

interface Props {
  pos: Posicao;
  altura: number;
  arrastavel?: boolean;
  zoom?: number;
  aoMover?: (p: Posicao) => void;
  children?: ReactNode;
}

function Seguir({ pos }: { pos: Posicao }) {
  const mapa = useMap();
  useEffect(() => {
    if (!mapa.getBounds().pad(-0.2).contains([pos.lat, pos.lon])) mapa.setView([pos.lat, pos.lon]);
  }, [mapa, pos.lat, pos.lon]);
  return null;
}

function Toque({ aoMover }: { aoMover: (p: Posicao) => void }) {
  useMapEvents({ click: (e) => aoMover({ lat: e.latlng.lat, lon: e.latlng.lng }) });
  return null;
}

class Protecao extends Component<{ fallback: ReactNode; children: ReactNode }, { erro: boolean }> {
  state = { erro: false };
  static getDerivedStateFromError() {
    return { erro: true };
  }
  render() {
    return this.state.erro ? this.props.fallback : this.props.children;
  }
}

export function Mapa({ pos, altura, arrastavel = false, zoom = 17, aoMover, children }: Props) {
  const fallback = (
    <div className="mapa mapa-fallback" style={{ height: altura }}>
      <MapPin size={56} color="var(--red)" fill="var(--red-tint)" />
      {children}
    </div>
  );
  return (
    <Protecao fallback={fallback}>
      <div className="mapa" style={{ height: altura }}>
        <MapContainer
          center={[pos.lat, pos.lon]}
          zoom={zoom}
          zoomControl={false}
          attributionControl={false}
          dragging={arrastavel}
          scrollWheelZoom={arrastavel}
          doubleClickZoom={arrastavel}
          touchZoom={arrastavel}
          style={{ height: "100%", width: "100%" }}
        >
          <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" maxZoom={19} />
          <Marker
            position={[pos.lat, pos.lon]}
            icon={PINO}
            draggable={arrastavel}
            eventHandlers={{
              dragend: (e) => {
                const ll = (e.target as L.Marker).getLatLng();
                aoMover?.({ lat: ll.lat, lon: ll.lng });
              },
            }}
          />
          <Seguir pos={pos} />
          {arrastavel && aoMover && <Toque aoMover={aoMover} />}
        </MapContainer>
        <span className="osm-credito">© OpenStreetMap</span>
        {children}
      </div>
    </Protecao>
  );
}
