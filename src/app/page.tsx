import { Suspense } from "react";
import { ChemistryARApp } from "@/components/ChemistryARApp";

export default function HomePage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-dvh items-center justify-center bg-[#f4f7f6] text-sm text-[#4a6660]">
          Loading ChemAR...
        </div>
      }
    >
      <ChemistryARApp />
    </Suspense>
  );
}
