import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api } from "../api/client";
import type { Car, Detailer, Driver, InventoryFilters, InventoryStats, Rental, UiAction, WorkOrder } from "../api/types";

interface FleetState {
  cars: Car[];
  allCars: Car[];
  stats: InventoryStats | null;
  workOrders: WorkOrder[];
  detailers: Detailer[];
  drivers: Driver[];
  rentals: Rental[];
  live: boolean;
  loading: boolean;
  filters: InventoryFilters;
  sort: string;
  groupBy: string;
  flagOverdue: boolean;
  selectedCarId: string | null;
  period: string;
  toast: string | null;
  setFilters: (f: InventoryFilters) => void;
  setSort: (s: string) => void;
  setGroupBy: (g: string) => void;
  setFlagOverdue: (v: boolean) => void;
  applyUiAction: (a: UiAction) => void;
  setSelectedCarId: (id: string | null) => void;
  setPeriod: (p: string) => void;
  showToast: (msg: string) => void;
  refresh: () => Promise<void>;
  resetDemo: () => Promise<void>;
}

const Ctx = createContext<FleetState | null>(null);

export function FleetProvider({ children }: { children: ReactNode }) {
  const [cars, setCars] = useState<Car[]>([]);
  const [allCars, setAllCars] = useState<Car[]>([]);
  const [stats, setStats] = useState<InventoryStats | null>(null);
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([]);
  const [detailers, setDetailers] = useState<Detailer[]>([]);
  const [drivers, setDrivers] = useState<Driver[]>([]);
  const [rentals, setRentals] = useState<Rental[]>([]);
  const [live, setLive] = useState(false);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState<InventoryFilters>({});
  const [sort, setSort] = useState("car_id");
  const [groupBy, setGroupBy] = useState("");
  const [flagOverdue, setFlagOverdue] = useState(false);
  const [selectedCarId, setSelectedCarId] = useState<string | null>(null);
  const [period, setPeriod] = useState("2026-11");
  const [toast, setToast] = useState<string | null>(null);

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(null), 3200);
  }, []);

  const refresh = useCallback(async () => {
    const params: Record<string, string> = {};
    Object.entries(filters).forEach(([k, v]) => {
      if (v) params[k] = String(v);
    });
    if (sort) params.sort = sort;
    const [carRes, allRes, statRes, woRes, detRes, drvRes, rentRes] = await Promise.all([
      api.cars(params),
      api.cars(),
      api.stats(params),
      api.workOrders(),
      api.detailers(),
      api.drivers(),
      api.rentals(),
    ]);
    setCars(carRes.cars);
    setAllCars(allRes.cars);
    setStats(statRes);
    setWorkOrders(woRes.work_orders);
    setDetailers(detRes.detailers);
    setDrivers(drvRes.drivers);
    setRentals(rentRes.rentals);
    setLoading(false);
  }, [filters, sort]);

  useEffect(() => {
    refresh().catch(() => setLoading(false));
  }, [refresh]);

  useEffect(() => {
    const es = new EventSource("/api/v1/events");
    es.onopen = () => setLive(true);
    es.onerror = () => setLive(false);
    const bump = () => {
      refresh().catch(() => undefined);
    };
    ["car.updated", "work_order.updated", "photo_request.created", "photo_request.uploaded", "cost.logged", "demo.reset", "telemetry.updated", "car.idle_after_detailing", "car.rejected", "rental.updated", "detailer.updated"].forEach(
      (name) => es.addEventListener(name, bump),
    );
    const payloadOf = (ev: Event) => {
      try {
        const data = JSON.parse((ev as MessageEvent).data);
        return data.payload || data;
      } catch {
        return {};
      }
    };
    es.addEventListener("photo_request.uploaded", (ev) => {
      const photo = payloadOf(ev).photo_request || {};
      const carId = photo.car_id || "a car";
      const task = photo.prompt ? `: ${photo.prompt}` : "";
      showToast(`Photo evidence uploaded for ${carId}${task}`);
    });
    es.addEventListener("car.rejected", (ev) => {
      const payload = payloadOf(ev);
      const carId = payload.car?.car_id || payload.work_order?.car_id || "Car";
      showToast(`${carId} sent back to servicing`);
    });
    es.addEventListener("inventory.view", (ev) => {
      try {
        const data = JSON.parse((ev as MessageEvent).data);
        applyUiAction(data.payload || data);
      } catch {
        /* ignore */
      }
    });
    es.addEventListener("car.idle_after_detailing", () => showToast("Car returned to Idle — available to earn"));
    es.addEventListener("demo.reset", () => {
      setFilters({});
      setSort("car_id");
      setGroupBy("");
      setFlagOverdue(false);
      showToast("Fleet data reset to baseline");
    });
    return () => es.close();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refresh, showToast]);

  const applyUiAction = useCallback((action: UiAction) => {
    if (action.filters) setFilters((prev) => ({ ...prev, ...action.filters }));
    if (action.sort) setSort(action.sort);
    if (action.group_by !== undefined && action.group_by !== null) setGroupBy(action.group_by || "");
    if (typeof action.flag_overdue === "boolean") setFlagOverdue(action.flag_overdue);
  }, []);

  const resetDemo = useCallback(async () => {
    await api.resetDemo();
    setFilters({});
    setSort("car_id");
    setGroupBy("");
    setFlagOverdue(false);
    await refresh();
  }, [refresh]);

  const value = useMemo(
    () => ({
      cars,
      allCars,
      stats,
      workOrders,
      detailers,
      drivers,
      rentals,
      live,
      loading,
      filters,
      sort,
      groupBy,
      flagOverdue,
      selectedCarId,
      period,
      toast,
      setFilters,
      setSort,
      setGroupBy,
      setFlagOverdue,
      applyUiAction,
      setSelectedCarId,
      setPeriod,
      showToast,
      refresh,
      resetDemo,
    }),
    [
      cars,
      allCars,
      stats,
      workOrders,
      detailers,
      drivers,
      rentals,
      live,
      loading,
      filters,
      sort,
      groupBy,
      flagOverdue,
      selectedCarId,
      period,
      toast,
      applyUiAction,
      showToast,
      refresh,
      resetDemo,
    ],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useFleet() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("FleetProvider missing");
  return ctx;
}
