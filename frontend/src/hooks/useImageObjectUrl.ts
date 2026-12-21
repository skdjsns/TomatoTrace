import { useEffect, useState } from "react";

import { apiBlob } from "../api";


export function useImageObjectUrl(imageId: string | null) {
  const [objectUrl, setObjectUrl] = useState<string | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!imageId) {
      setObjectUrl(null);
      return;
    }

    let active = true;
    let createdUrl = "";
    setError("");
    apiBlob(`/images/${encodeURIComponent(imageId)}/content`)
      .then((blob) => {
        if (!active) return;
        createdUrl = URL.createObjectURL(blob);
        setObjectUrl(createdUrl);
      })
      .catch((reason: Error) => {
        if (active) setError(reason.message);
      });

    return () => {
      active = false;
      if (createdUrl) URL.revokeObjectURL(createdUrl);
    };
  }, [imageId]);

  return { objectUrl, error };
}
