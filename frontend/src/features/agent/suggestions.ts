import type { Car, InventoryStats, Rental, WorkOrder } from "../../api/types";

export function liveSuggestions({
  cars,
  stats,
  rentals,
  workOrders,
  page,
}: {
  cars: Car[];
  stats: InventoryStats | null;
  rentals: Rental[];
  workOrders: WorkOrder[];
  page: string;
}) {
  const items: string[] = [];
  const overdueIdle = cars.find((car) => car.clean_overdue && car.status === "idle");
  if (overdueIdle) items.push(`${overdueIdle.car_id} is overdue for a clean. Send it to a detailer`);
  const losingRental = rentals.find((rental) => rental.status !== "booked" && rental.margin < 0);
  if (losingRental) items.push("Which rented cars haven't covered their cost?");
  const pendingPhoto = workOrders.find((wo) => wo.status === "open" && wo.pending_photo_count > 0);
  if (pendingPhoto) items.push(`Show photo evidence for ${pendingPhoto.car_id}`);
  if (stats?.overdue_service_count) items.push("Which cars are overdue for servicing?");
  if (page === "margin") {
    items.push("Which cars lost money in November 2026?");
    items.push("Compare own fleet margin with rented cars");
  } else {
    items.push("Summarize the fleet");
    items.push("Which cars lost money in November 2026?");
  }
  items.push("List the rented cars that are running now");
  return Array.from(new Set(items)).slice(0, 6);
}
