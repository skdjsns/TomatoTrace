import {createContext, useContext} from "react";

// These four locations follow data/mock/shared_v1/zones.json.
export const ZONES = [
  { id: "zone-east-north", stage: "开花期", name: "东棚北区", position: "north-east" },
  { id: "zone-east-south", stage: "开花期", name: "东棚南区", position: "south-east" },
  { id: "zone-west-north", stage: "结果期", name: "西棚北区", position: "north-west" },
  { id: "zone-west-south", stage: "结果期", name: "西棚南区", position: "south-west" },
] as const;


export const ZoneContext = createContext({
  zone: ZONES[0] as (typeof ZONES)[number],
  selectZone: (_id: string) => {},
});
export function useZone() { return useContext(ZoneContext); }
