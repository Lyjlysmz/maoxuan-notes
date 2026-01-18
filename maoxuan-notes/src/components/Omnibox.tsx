import React from 'react';
import './Omnibox.css';

interface OmniboxProps {
  onSearch: (query: string) => void;
}

export const Omnibox: React.FC<OmniboxProps> = ({ onSearch }) => {
  return (
    <div className="omnibox-container" role="search">
      <input
        type="text"
        className="omnibox-input"
        placeholder="Search works, notes, or refs..."
        onChange={(e) => onSearch(e.target.value)}
        aria-label="Search"
      />
      <span className="omnibox-icon">/</span>
    </div>
  );
};
