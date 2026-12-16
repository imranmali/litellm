"use client";

import React, { useMemo } from "react";
import { useTranslation } from "react-i18next";

import SummaryCard from "@/components/shared/SummaryCard";
import {
  autorouterOf,
  cachingOf,
  compressionOf,
  gatewayAttributedCachingOf,
  savedTokensOf,
  sumOverDays,
  usd,
} from "@/app/(dashboard)/cost-optimization/_components/costOptimizationUtils";
import { DailyData } from "@/components/UsagePage/types";
import { formatNumberWithCommas } from "@/utils/dataUtils";

const useSavingsTotals = (results: DailyData[]) =>
  useMemo(
    () => ({
      compression: sumOverDays(results, compressionOf),
      caching: sumOverDays(results, cachingOf),
      autorouter: sumOverDays(results, autorouterOf),
      gatewayAttributedCaching: sumOverDays(results, gatewayAttributedCachingOf),
      savedTokens: sumOverDays(results, savedTokensOf),
    }),
    [results],
  );

const SavingsTiles = ({ results, isLoading }: { results: DailyData[]; isLoading: boolean }) => {
  const { t } = useTranslation();
  const totals = useSavingsTotals(results);

  return (
    <div aria-busy={isLoading}>
      <p className="mb-3 text-sm text-muted-foreground">{t("shared.savingsTiles.independentBaselines")}</p>
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        <SummaryCard
          label={t("shared.savingsTiles.compression.label")}
          value={usd(totals.compression)}
          hint={t("shared.savingsTiles.compression.hint", { tokens: formatNumberWithCommas(totals.savedTokens) })}
          info={t("shared.savingsTiles.compression.info")}
        />
        <SummaryCard
          label={t("shared.savingsTiles.caching.label")}
          value={usd(totals.gatewayAttributedCaching)}
          hint={t("shared.savingsTiles.caching.hint")}
          secondary={{ label: t("shared.savingsTiles.caching.total"), value: usd(totals.caching) }}
          info={t("shared.savingsTiles.caching.info")}
        />
        <SummaryCard
          label={t("shared.savingsTiles.autorouter.label")}
          value={usd(totals.autorouter)}
          hint={t("shared.savingsTiles.autorouter.hint")}
          info={t("shared.savingsTiles.autorouter.info")}
        />
      </div>
    </div>
  );
};

export default SavingsTiles;
