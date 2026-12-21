import React from 'react';
import {Composition} from 'remotion';
import {Edicao} from './Edicao';
import plano from '../public/plano.json';

export const Root: React.FC = () => (
  <Composition id="Edicao" component={Edicao} fps={plano.fps}
    durationInFrames={Math.round(plano.duracao * plano.fps)} width={plano.largura ?? 1080} height={plano.altura ?? 1920} />
);
