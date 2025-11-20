/* Copyright 2024 Marimo. All rights reserved. */

import {
  TypeIcon,
  HashIcon,
  CalendarIcon,
  ToggleLeftIcon,
  TextIcon,
  CheckCircle2Icon,
  CircleIcon,
} from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import type { ColumnDataTypes } from "../data-frames/types";
import { Input } from "@/components/ui/input";

interface FieldExplorerPanelProps {
  availableColumns: string[];
  selectedColumns: string[];
  columns: ColumnDataTypes;
  columnStats: Record<string, { unique_count: number; sample_values: any[] }>;
  onColumnToggle: (column: string) => void;
  onSelectAll: () => void;
  onDeselectAll: () => void;
  getColumnStats: (req: { column: string }) => Promise<{
    column: string;
    unique_values: number;
    null_count: number;
    data_type: string;
    sample_values: any[];
    top_values: [any, number][];
    numeric_stats: Record<string, number> | null;
  }>;
}

function getDataTypeIcon(dataType: string) {
  switch (dataType) {
    case "integer":
    case "number":
      return <HashIcon className="w-3.5 h-3.5" />;
    case "date":
    case "datetime":
      return <CalendarIcon className="w-3.5 h-3.5" />;
    case "boolean":
      return <ToggleLeftIcon className="w-3.5 h-3.5" />;
    case "string":
      return <TextIcon className="w-3.5 h-3.5" />;
    default:
      return <TypeIcon className="w-3.5 h-3.5" />;
  }
}

function getDataTypeColor(dataType: string): string {
  switch (dataType) {
    case "integer":
    case "number":
      return "text-blue-600 dark:text-blue-400";
    case "date":
    case "datetime":
      return "text-purple-600 dark:text-purple-400";
    case "boolean":
      return "text-green-600 dark:text-green-400";
    case "string":
      return "text-orange-600 dark:text-orange-400";
    default:
      return "text-gray-600 dark:text-gray-400";
  }
}

export const FieldExplorerPanel = ({
  availableColumns,
  selectedColumns,
  columns,
  columnStats,
  onColumnToggle,
  onSelectAll,
  onDeselectAll,
}: FieldExplorerPanelProps) => {
  const [searchFilter, setSearchFilter] = useState("");

  const filteredColumns = availableColumns.filter((col) =>
    col.toLowerCase().includes(searchFilter.toLowerCase()),
  );

  const selectedSet = new Set(selectedColumns);

  return (
    <div className="border rounded-lg p-4">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold">Available Fields</h3>
        <div className="flex gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={onSelectAll}
            className="h-7 text-xs"
          >
            Select All
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={onDeselectAll}
            className="h-7 text-xs"
          >
            Deselect All
          </Button>
        </div>
      </div>

      <Input
        type="text"
        placeholder="Filter fields..."
        value={searchFilter}
        onChange={(e) => setSearchFilter(e.target.value)}
        className="mb-3 h-8"
      />

      <ScrollArea className="h-[400px]">
        <div className="space-y-2">
          {filteredColumns.map((column) => {
            const dataType = columns.get(column) || "unknown";
            const isSelected = selectedSet.has(column);
            const stats = columnStats[column];

            return (
              <button
                key={column}
                onClick={() => onColumnToggle(column)}
                className={`w-full text-left p-3 rounded-md border transition-colors hover:bg-accent ${
                  isSelected
                    ? "border-primary bg-primary/5"
                    : "border-border bg-background"
                }`}
              >
                <div className="flex items-start gap-3">
                  {/* Selection indicator */}
                  <div className="mt-0.5">
                    {isSelected ? (
                      <CheckCircle2Icon className="w-4 h-4 text-primary" />
                    ) : (
                      <CircleIcon className="w-4 h-4 text-muted-foreground" />
                    )}
                  </div>

                  {/* Field info */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <div className={getDataTypeColor(dataType)}>
                        {getDataTypeIcon(dataType)}
                      </div>
                      <span className="font-medium text-sm truncate">
                        {column}
                      </span>
                    </div>

                    <div className="flex items-center gap-2 flex-wrap">
                      <Badge
                        variant="secondary"
                        className="text-xs font-normal"
                      >
                        {dataType}
                      </Badge>
                      {stats && (
                        <>
                          <Badge
                            variant="outline"
                            className="text-xs font-normal"
                          >
                            {stats.unique_count} unique
                          </Badge>
                          {stats.sample_values.length > 0 && (
                            <span className="text-xs text-muted-foreground truncate">
                              e.g., {String(stats.sample_values[0])}
                            </span>
                          )}
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </ScrollArea>

      {filteredColumns.length === 0 && (
        <div className="text-center py-8 text-sm text-muted-foreground">
          No fields match your filter
        </div>
      )}
    </div>
  );
};
