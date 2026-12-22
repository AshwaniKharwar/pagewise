import { writeFileSync } from "node:fs";
import { documentationToMarkdown } from "../lib/docs/siteDocumentation";

writeFileSync("public/docs.txt", documentationToMarkdown());
