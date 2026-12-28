// The parts of N3.js (https://github.com/rdfjs/N3.js, MIT) that ProntoView uses, imported from its source modules so
// the page carries no stream code.

interface N3Term { termType: 'NamedNode' | 'BlankNode' | 'Literal' | 'DefaultGraph' | 'Variable' | 'Quad'; value: string;
                   language?: string; datatype?: N3Term }
interface N3Quad { subject: N3Term; predicate: N3Term; object: N3Term; graph: N3Term }

declare module 'n3/src/N3Parser' {
  export default class N3Parser {
    constructor(options?: { baseIRI?: string; format?: string; blankNodePrefix?: string });
    parse(input: string, onQuad?: null, onPrefix?: (prefix: string, iri: N3Term) => void): N3Quad[];
  }
}
declare module 'n3/src/N3Writer' {
  export default class N3Writer {
    constructor(options?: { prefixes?: Record<string, string>; format?: string });
    addQuad(quad: N3Quad): void;
    end(done: (error: Error | null, result: string) => void): void;
  }
}
declare module 'n3/src/N3DataFactory' {
  const factory: {
    namedNode(iri: string): N3Term; blankNode(name?: string): N3Term;
    literal(value: string, languageOrDatatype?: string | N3Term): N3Term; quad(s: N3Term, p: N3Term, o: N3Term, g?: N3Term): N3Quad;
  };
  export default factory;
}
