import { useSearchParams } from "react-router-dom";

const OPEN_COMPLAINT_KEY = "complaint";

/**
 * Which complaint shows its timeline in place (no separate details page). Kept in the address
 * (`?complaint=<id>`), next to the search and filters, so a link in an email opens the list with it shown.
 */
export function useOpenComplaint() {
  const [address, setAddress] = useSearchParams();
  const openComplaintId = address.get(OPEN_COMPLAINT_KEY);

  function toggle(complaintId: string) {
    setAddress(
      (current) => {
        const next = new URLSearchParams(current);
        if (current.get(OPEN_COMPLAINT_KEY) === complaintId) next.delete(OPEN_COMPLAINT_KEY);
        else next.set(OPEN_COMPLAINT_KEY, complaintId);
        return next;
      },
      { replace: true },
    );
  }

  return { openComplaintId, toggle };
}
