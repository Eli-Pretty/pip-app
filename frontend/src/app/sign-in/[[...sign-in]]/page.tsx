import { SignIn } from "@clerk/nextjs";
import { Suspense } from "react";

export default function SignInPage() {
  // Clerk's component reads the URL at runtime, which Next.js 16 only allows
  // inside a Suspense boundary.
  return (
    <div className="flex justify-center py-8">
      <Suspense>
        <SignIn />
      </Suspense>
    </div>
  );
}
