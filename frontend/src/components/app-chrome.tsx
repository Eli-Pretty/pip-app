"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { useGameState } from "@/lib/use-game-state";
import { AddTaskDialog } from "./add-task-dialog";

const TABS = [
  { href: "/", label: "Home" },
  { href: "/tasks", label: "Tasks" },
];

/** The bottom tab bar and the round "+" button, shown while signed in. */
export function AppChrome() {
  const pathname = usePathname();
  const { data } = useGameState();
  const [adding, setAdding] = useState(false);

  return (
    <>
      <nav
        aria-label="Main"
        className="fixed inset-x-0 bottom-0 z-40 border-t border-neutral-200 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur"
      >
        <ul className="mx-auto flex max-w-md">
          {TABS.map((tab) => {
            const active = pathname === tab.href;
            return (
              <li key={tab.href} className="flex-1">
                <Link
                  href={tab.href}
                  aria-current={active ? "page" : undefined}
                  className={`block py-3 text-center text-sm font-medium ${
                    active ? "text-emerald-700" : "text-neutral-500"
                  }`}
                >
                  {tab.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {data && (
        <>
          <button
            type="button"
            onClick={() => setAdding(true)}
            aria-label="Add task"
            className="fixed bottom-[calc(4rem+env(safe-area-inset-bottom))] right-4 z-40 flex h-14 w-14 items-center justify-center rounded-full bg-emerald-600 text-3xl leading-none text-white shadow-lg hover:bg-emerald-700"
          >
            +
          </button>
          <AddTaskDialog
            open={adding}
            onClose={() => setAdding(false)}
            today={data.today}
          />
        </>
      )}
    </>
  );
}
