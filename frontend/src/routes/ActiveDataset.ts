import { useOutletContext } from "react-router";

export interface ActiveDatasetContext {
  dataset: string | null;
  datasetLabel: string | null;
  selectDataset: (id: string, name?: string) => void;
}

export function useActiveDataset() {
  return useOutletContext<ActiveDatasetContext>();
}
