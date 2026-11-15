import { useOutletContext } from "react-router";

export interface ActiveDatasetContext {
  dataset: string | null;
  selectDataset: (id: string) => void;
}

export function useActiveDataset() {
  return useOutletContext<ActiveDatasetContext>();
}
